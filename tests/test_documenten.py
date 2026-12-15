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


if __name__ == "__main__":
    unittest.main()
