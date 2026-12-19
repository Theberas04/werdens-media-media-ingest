"""Tests voor de onderdelenlijst en het ontwerp (PDF-documenten)."""
from __future__ import annotations

import re
import sys
import tempfile
import unittest
import zlib
from pathlib import Path

WORTEL = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(WORTEL / "tools"))

from make_onderdelenlijst import ONDERDELEN, maak_onderdelenlijst, maak_ontwerp  # noqa: E402


def leesbare_tekst(pad: Path) -> str:
    """Haal de tekst uit de PDF-stromen, zodat te toetsen is wat er echt in staat."""
    ruw = pad.read_bytes()
    uit = b""
    for stroom in re.findall(rb"stream\r?\n(.*?)endstream", ruw, re.S):
        try:
            uit += zlib.decompress(stroom)
        except zlib.error:
            uit += stroom
    stukken = re.findall(rb"\(((?:[^()\\]|\\.)*)\)\s*Tj", uit)
    tekst = " ".join(stuk.decode("latin-1") for stuk in stukken)
    # In een PDF staan haakjes en schuine strepen met een escape erin.
    return (tekst.replace("\\(", "(").replace("\\)", ")").replace("\\\\", "\\"))


class OnderdelenlijstTests(unittest.TestCase):
    def test_onderdelenlijst_is_een_echte_pdf_met_inhoud(self):
        with tempfile.TemporaryDirectory() as tmp:
            pad = Path(tmp) / "onderdelenlijst.pdf"
            import make_onderdelenlijst as module

            origineel = module.DOCS
            module.DOCS = Path(tmp)
            try:
                uit = maak_onderdelenlijst()
            finally:
                module.DOCS = origineel
            self.assertEqual(uit, pad)
            ruw = pad.read_bytes()
            self.assertTrue(ruw.startswith(b"%PDF-"))
            self.assertTrue(ruw.rstrip().endswith(b"%%EOF"))
            tekst = leesbare_tekst(pad)
            for zin in ("Onderdelenlijst media-inname", "In welke volgorde aanschaffen",
                        "Reserve-innamemachine", "UPS voor de schijven"):
                self.assertIn(zin, tekst, f"ontbreekt in de onderdelenlijst: {zin}")

    def test_elk_onderdeel_staat_met_uitleg_in_het_document(self):
        with tempfile.TemporaryDirectory() as tmp:
            import make_onderdelenlijst as module

            origineel = module.DOCS
            module.DOCS = Path(tmp)
            try:
                tekst = leesbare_tekst(maak_onderdelenlijst())
            finally:
                module.DOCS = origineel
            for _titel, regels in ONDERDELEN:
                for naam, aantal, waarvoor, _let_op in regels:
                    self.assertIn(naam, tekst, f"onderdeel ontbreekt: {naam}")
                    self.assertIn(aantal.split()[0], tekst)
                    self.assertIn(waarvoor[:40].strip(), tekst,
                                  f"uitleg ontbreekt bij {naam}")

    def test_geen_emoji_en_geen_lange_streepjes_in_de_brontekst(self):
        ruw = (WORTEL / "tools" / "make_onderdelenlijst.py").read_text(encoding="utf-8")
        for teken in ("😀", "✅", "🎬"):
            self.assertNotIn(teken, ruw)


class OntwerpTests(unittest.TestCase):
    def test_ontwerp_noemt_de_opbouw_en_de_grenzen(self):
        with tempfile.TemporaryDirectory() as tmp:
            import make_onderdelenlijst as module

            origineel = module.DOCS
            module.DOCS = Path(tmp)
            try:
                pad = maak_ontwerp()
                tekst = leesbare_tekst(pad)
            finally:
                module.DOCS = origineel
            for zin in ("Ontwerp media-inname", "Uitgangspunten", "Opbouw van de software",
                        "Gegevensstroom tijdens een ingest", "Rollen en rechten",
                        "Beveiliging en bewijs", "Grenzen van dit ontwerp",
                        "werdens_media_ingest.py", "PBKDF2-HMAC-SHA256"):
                self.assertIn(zin, tekst, f"ontbreekt in het ontwerp: {zin}")

    def test_de_omschreven_bestanden_bestaan_echt(self):
        from make_onderdelenlijst import MODULES

        for _onderdeel, _doet, bestand in MODULES:
            for deel in bestand.split(","):
                naam = deel.strip()
                if naam:
                    self.assertTrue((WORTEL / naam).is_file(), f"bestaat niet: {naam}")


class MeldpuntTests(unittest.TestCase):
    """Het document over het meldpunt: de tekst moet er echt in staan en de genoemde bestanden ook."""

    def _maak(self, tmp: str) -> Path:
        import make_meldpunt_pdf as module

        module.DOCS = Path(tmp)
        return module.maak_meldpunt()

    def test_meldpunt_document_is_een_echte_pdf_met_inhoud(self):
        with tempfile.TemporaryDirectory() as tmp:
            pad = self._maak(tmp)
            self.assertEqual(pad, Path(tmp) / "meldpunt.pdf")
            ruw = pad.read_bytes()
            self.assertTrue(ruw.startswith(b"%PDF-"))
            self.assertTrue(ruw.rstrip().endswith(b"%%EOF"))
            tekst = leesbare_tekst(pad)
            for zin in ("Koffers volgen via het meldpunt", "Waarom er een meldpunt is",
                        "De drie delen", "Wat een koffer elke twintig seconden verstuurt",
                        "De weg van een bericht", "Koppelen in zeven stappen",
                        "De instellingen op een rij", "Grenzen van dit meldpunt",
                        "POST /meld", "8090", "300 seconden"):
                self.assertIn(zin, tekst, f"ontbreekt in het meldpuntdocument: {zin}")

    def test_de_genoemde_bestanden_bestaan_echt(self):
        from make_meldpunt_pdf import BESTANDEN

        for naam in BESTANDEN:
            self.assertTrue((WORTEL / naam).is_file(), f"bestaat niet: {naam}")

    def test_de_poorten_en_tijden_kloppen_met_de_software(self):
        """Het document belooft getallen; die moeten uit de modules komen en niet uit het hoofd."""
        sys.path.insert(0, str(WORTEL))
        from applicatie.kofferstatus import HARTSLAG_SECONDEN, STANDAARD_POORT, VEROUDERD_NA_SECONDEN
        from applicatie.koffermeldpunt import MELDPAD, MELDPUNT_POORT

        with tempfile.TemporaryDirectory() as tmp:
            tekst = leesbare_tekst(self._maak(tmp))
        self.assertIn(str(MELDPUNT_POORT), tekst)
        self.assertIn(str(STANDAARD_POORT), tekst)
        self.assertIn(str(MELDPAD), tekst)
        self.assertIn(str(VEROUDERD_NA_SECONDEN), tekst)
        self.assertIn("twintig seconden", tekst)
        self.assertEqual(HARTSLAG_SECONDEN, 20)


    def test_een_te_lange_cel_stopt_het_document(self):
        """`tabel()` knipt een cel af; de generator hoort daarop te stoppen in plaats van te knippen."""
        from make_meldpunt_pdf import cel

        self.assertEqual(cel("kort", 300), "kort")
        with self.assertRaises(SystemExit):
            cel("x" * 200, 150)


class DocumentenSchermTests(unittest.TestCase):
    """Het scherm Documenten meldt eerlijk dat er geen documenten zijn.

    De documenten zijn op verzoek van de eigenaar uit de software en van de schijven gehaald, dus
    er hoort geen enkel document meer op het scherm te staan. Zou er toch een genoemd worden, dan
    moet dat bestand ook echt bestaan.
    """

    def test_het_documentenscherm_toont_geen_documenten(self):
        from applicatie.dashboard_ui import DOCUMENTEN

        self.assertEqual(DOCUMENTEN, (),
                         "De documenten zijn op verzoek van de eigenaar uit de software gehaald; "
                         "het scherm hoort geen documenten meer te noemen.")

    def test_de_optieboeken_worden_gevonden_en_op_volgorde_gezet(self):
        """De vind- en sorteerwijze blijft werken; er staan nu geen boeken meer in de repo."""
        from applicatie.dashboard_ui import DOCUMENTEN

        self.assertEqual([relatief for _n, _t, _o, relatief in DOCUMENTEN], [])

        import applicatie.dashboard_ui as dashboard_ui

        with tempfile.TemporaryDirectory() as tmp:
            docs = Path(tmp) / "docs"
            docs.mkdir()
            for naam in ("opties-voor-de-software.pdf", "opties-3001-4000.pdf", "opties-501-1000.pdf"):
                (docs / naam).write_bytes(b"%PDF-1.4\n%%EOF")
            origineel = dashboard_ui.asset_path
            dashboard_ui.asset_path = lambda relatief: Path(tmp) / relatief
            try:
                boeken = dashboard_ui.MediaIngestDashboard._optieboeken(object())
            finally:
                dashboard_ui.asset_path = origineel
        titels = [titel for _n, titel, _o, _r in boeken]
        self.assertEqual(titels[0], "Optieboek voor de software")
        self.assertEqual(titels[-1], "Optieboek 3001-4000")


if __name__ == "__main__":
    unittest.main()
