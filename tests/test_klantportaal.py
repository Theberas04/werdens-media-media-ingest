"""Tests voor het klantportaal: een zelfstandige pagina voor de opdrachtgever."""
from __future__ import annotations

import hashlib
import json
import re
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from klant.klantportaal import lees_manifest, portaal_html, schrijf_portaal
from werdens_media_ingest import ingest_card, verify_manifest

WORTEL = Path(__file__).resolve().parent.parent
MANIFEST = "WERDENS_MEDIA_SHA256.json"


def maak_kopie(root: Path, *, kaart: str = "CAM-A-001", productie: str = "Bruiloft Van Dijk") -> Path:
    """Een echte gecontroleerde kopie, zoals de ingest hem achterlaat."""
    kaartmap = root / "kaart"
    kaartmap.mkdir()
    kaartmap.joinpath("clip01.mov").write_bytes(b"eerste-beeld" * 1000)
    kaartmap.joinpath("clip02.mov").write_bytes(b"tweede-beeld" * 500)
    a, b = root / "ssd-a", root / "ssd-b"
    a.mkdir(); b.mkdir()
    resultaat = ingest_card(kaartmap, [a, b], kaart, productie, health_check=False)
    return Path(resultaat["destinations"][0])


class PortaalInhoudTests(unittest.TestCase):
    def test_pagina_noemt_de_bestanden_en_de_controlewaarden(self):
        with tempfile.TemporaryDirectory() as tmp:
            kopie = maak_kopie(Path(tmp))
            html = portaal_html(kopie, klant="Familie Van Dijk")
            self.assertIn("Familie Van Dijk", html)
            self.assertIn("Bruiloft Van Dijk", html)
            self.assertIn("CAM-A-001", html)
            manifest = lees_manifest(kopie)
            for item in manifest["files"]:
                self.assertIn(item["path"], html)
                self.assertIn(item["sha256"], html)
            self.assertIn("2 bestand(en)", html)

    def test_pagina_werkt_zonder_internet(self):
        with tempfile.TemporaryDirectory() as tmp:
            html = portaal_html(maak_kopie(Path(tmp)), klant="Kade BV")
            self.assertNotIn("http://", html)
            self.assertNotIn("https://", html)
            self.assertNotIn("<script", html)
            self.assertNotIn("<img", html)

    def test_pagina_vermeldt_de_controle_als_die_gedraaid_is(self):
        with tempfile.TemporaryDirectory() as tmp:
            kopie = maak_kopie(Path(tmp))
            controle = verify_manifest(kopie / MANIFEST)
            html = portaal_html(kopie, klant="Kade BV", controle=controle)
            self.assertIn("gecontroleerd opnieuw nagekeken", html)
            self.assertIn("Alle bestanden komen overeen met het manifest.", html)

    def test_afwijking_wordt_eerlijk_op_de_pagina_gezet(self):
        with tempfile.TemporaryDirectory() as tmp:
            kopie = maak_kopie(Path(tmp))
            kopie.joinpath("clip01.mov").write_bytes(b"aangepast" * 1000)
            controle = verify_manifest(kopie / MANIFEST)
            html = portaal_html(kopie, klant="Kade BV", controle=controle)
            self.assertIn("let op: afwijking gevonden", html)
            self.assertNotIn("Alle bestanden komen overeen", html)

    def test_bestandsnamen_kunnen_geen_html_uitvoeren(self):
        with tempfile.TemporaryDirectory() as tmp:
            kopie = Path(tmp) / "kopie"
            kopie.mkdir()
            (kopie / MANIFEST).write_text(json.dumps({
                "organization": "Werdens Media", "card_id": "CAM-X", "shoot": "Test <b>vet</b>",
                "created_utc": "2026-12-15T09:00:00+00:00",
                "files": [{"path": "<script>alert(1)</script>.mov", "size": 10,
                           "sha256": "a" * 64}],
            }), encoding="utf-8")
            html = portaal_html(kopie, klant='Sanne "de baas" & co')
            self.assertNotIn("<script>alert", html)
            self.assertIn("&lt;script&gt;alert(1)&lt;/script&gt;.mov", html)
            self.assertIn("&amp; co", html)
            self.assertIn("Test &lt;b&gt;vet&lt;/b&gt;", html)

    def test_lege_of_ontbrekende_map_wordt_gemeld(self):
        with tempfile.TemporaryDirectory() as tmp:
            with self.assertRaises(ValueError):
                lees_manifest(Path(tmp) / "bestaat-niet")
            leeg = Path(tmp) / "leeg"
            leeg.mkdir()
            with self.assertRaises(ValueError) as fout:
                lees_manifest(leeg)
            self.assertIn(MANIFEST, str(fout.exception))

    def test_kapot_manifest_wordt_gemeld(self):
        with tempfile.TemporaryDirectory() as tmp:
            kopie = Path(tmp) / "kopie"
            kopie.mkdir()
            kopie.joinpath(MANIFEST).write_text("{}", encoding="utf-8")
            with self.assertRaises(ValueError):
                lees_manifest(kopie)

    def test_schrijven_maakt_het_bestand_aan(self):
        with tempfile.TemporaryDirectory() as tmp:
            kopie = maak_kopie(Path(tmp))
            pad = schrijf_portaal(kopie, Path(tmp) / "uit" / "portaal.html", klant="Kade BV")
            self.assertTrue(pad.is_file())
            tekst = pad.read_text(encoding="utf-8")
            self.assertIn("Kade BV", tekst)
            self.assertIn("certutil", tekst.lower())

    def test_grote_en_kleine_bestanden_worden_leesbaar_weergegeven(self):
        with tempfile.TemporaryDirectory() as tmp:
            kopie = Path(tmp) / "kopie"
            kopie.mkdir()
            kopie.joinpath(MANIFEST).write_text(json.dumps({
                "card_id": "CAM-Y", "shoot": "Test", "created_utc": "2026-12-15T09:00:00+00:00",
                "files": [{"path": "klein.mov", "size": 900, "sha256": "b" * 64},
                          {"path": "groot.mov", "size": 3 * 1024 ** 3, "sha256": "c" * 64}],
            }), encoding="utf-8")
            html = portaal_html(kopie)
            self.assertIn("900 B", html)
            self.assertIn("3.0 GB", html)


class OpdrachtregelTests(unittest.TestCase):
    def test_klantportaal_maken_vanaf_de_opdrachtregel(self):
        with tempfile.TemporaryDirectory() as tmp:
            kopie = maak_kopie(Path(tmp))
            uit = subprocess.run([sys.executable, str(WORTEL / "werdens_media_ingest.py"),
                                  "--klantportaal", str(kopie), "--klant", "Familie Van Dijk",
                                  "--portaal-uit", str(Path(tmp) / "portaal.html")],
                                 capture_output=True, text=True, cwd=WORTEL)
            self.assertEqual(uit.returncode, 0, uit.stderr)
            uitslag = json.loads(uit.stdout)
            self.assertEqual(uitslag["controle"], "verified")
            inhoud = Path(uitslag["klantportaal"]).read_text(encoding="utf-8")
            self.assertIn("Familie Van Dijk", inhoud)
            self.assertIn("CAM-A-001", inhoud)

    def test_zonder_manifest_geeft_de_opdrachtregel_een_duidelijke_fout(self):
        with tempfile.TemporaryDirectory() as tmp:
            uit = subprocess.run([sys.executable, str(WORTEL / "werdens_media_ingest.py"),
                                  "--klantportaal", tmp], capture_output=True, text=True, cwd=WORTEL)
            self.assertEqual(uit.returncode, 2)
            self.assertIn("WERDENS_MEDIA_SHA256.json", uit.stderr)

    def test_de_pagina_verwijst_naar_het_echte_manifest(self):
        with tempfile.TemporaryDirectory() as tmp:
            kopie = maak_kopie(Path(tmp))
            html = portaal_html(kopie)
            manifest = json.loads(kopie.joinpath(MANIFEST).read_text(encoding="utf-8"))
            for item in manifest["files"]:
                ruw = kopie.joinpath(*Path(item["path"]).parts).read_bytes()
                self.assertEqual(hashlib.sha256(ruw).hexdigest(), item["sha256"])
                self.assertIn(item["sha256"], html)


if __name__ == "__main__":
    unittest.main()
