"""Tests voor de doorvoer per bestemming en het direct schrijven."""
from __future__ import annotations

import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from werdens_media_ingest import _vertraagd_lezen, ingest_card

WORTEL = Path(__file__).resolve().parent.parent


def maak_kaart(root: Path, *, naam: str = "card", bytes_per_bestand: int = 1_500_000) -> Path:
    kaart = root / naam
    kaart.mkdir(parents=True, exist_ok=True)
    for nummer in (1, 2):
        kaart.joinpath(f"clip{nummer:02d}.mov").write_bytes(bytes([nummer]) * bytes_per_bestand)
    return kaart


class DirectSchrijvenTests(unittest.TestCase):
    def test_direct_schrijven_maakt_hetzelfde_bestand(self):
        with tempfile.TemporaryDirectory() as tmp:
            bron = Path(tmp) / "bron.bin"
            bron.write_bytes(b"abcdef" * 200_000)
            gewoon, _, _ = _vertraagd_lezen(bron, Path(tmp) / "gewoon.bin", max_bytes_per_second=None,
                                            delay_seconds=0.0, vorige_einde=0.0)
            direct, _, _ = _vertraagd_lezen(bron, Path(tmp) / "direct.bin", max_bytes_per_second=None,
                                            delay_seconds=0.0, vorige_einde=0.0, direct_schrijven=True)
            self.assertEqual(gewoon, direct)
            self.assertEqual((Path(tmp) / "direct.bin").read_bytes(), bron.read_bytes())

    def test_direct_schrijven_weigert_een_bestaand_bestand(self):
        with tempfile.TemporaryDirectory() as tmp:
            bron = Path(tmp) / "bron.bin"
            bron.write_bytes(b"x" * 10)
            doel = Path(tmp) / "bestaat.bin"
            doel.write_bytes(b"al bezet")
            with self.assertRaises(FileExistsError):
                _vertraagd_lezen(bron, doel, max_bytes_per_second=None, delay_seconds=0.0,
                                 vorige_einde=0.0, direct_schrijven=True)


class DoorvoerPerBestemmingTests(unittest.TestCase):
    def test_resultaat_noemt_elke_bestemming_apart(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            kaart = maak_kaart(root)
            a, b = root / "copy-a", root / "copy-b"
            a.mkdir(); b.mkdir()
            resultaat = ingest_card(kaart, [a, b], "TEST-DIRECT", "Demo shoot", health_check=False)
            self.assertEqual(resultaat["status"], "verified")
            per_bestemming = resultaat["throughput_per_destination"]
            self.assertEqual(len(per_bestemming), 2)
            for regel, doel in zip(per_bestemming, (a, b)):
                self.assertIn("Demo_shoot", regel["destination"])
                self.assertEqual(regel["files"], 2)
                self.assertEqual(regel["bytes"], 3_000_000)
                self.assertTrue(regel["mbps"] is None or regel["mbps"] > 0)
            self.assertEqual({(regel["destination"].count("copy-a"), regel["destination"].count("copy-b"))
                              for regel in per_bestemming}, {(1, 0), (0, 1)})
            self.assertEqual(resultaat["throughput_mbps"] > 0, True)

    def test_direct_schrijven_staat_in_het_resultaat(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            kaart = maak_kaart(root)
            a, b = root / "copy-a", root / "copy-b"
            a.mkdir(); b.mkdir()
            resultaat = ingest_card(kaart, [a, b], "TEST-DW", "Demo shoot", health_check=False,
                                    direct_write=True)
            self.assertTrue(resultaat["direct_write"])
            self.assertEqual(resultaat["status"], "verified")
            for doel in (a, b):
                self.assertTrue((doel / "Demo_shoot" / "TEST-DW" / "clip01.mov").is_file())

    def test_bestemmingen_met_weinig_data_geven_geen_verzonnen_snelheid(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            kaart = root / "card"
            kaart.mkdir()
            kaart.joinpath("klein.mov").write_bytes(b"x" * 1024)
            a, b = root / "copy-a", root / "copy-b"
            a.mkdir(); b.mkdir()
            resultaat = ingest_card(kaart, [a, b], "TEST-KLEIN", "Klein", health_check=False)
            self.assertTrue(all(regel["mbps"] is None for regel in resultaat["throughput_per_destination"]))


class VoortgangTellersTests(unittest.TestCase):
    def test_voortgang_meldt_bestanden_omvang_tempo_en_tijd(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            kaart = maak_kaart(root)
            a, b = root / "copy-a", root / "copy-b"
            a.mkdir(); b.mkdir()
            gezien: list[dict] = []
            resultaat = ingest_card(kaart, [a, b], "TEST-TELLERS", "Demo shoot", health_check=False,
                                    progress=gezien.append)
            self.assertEqual(resultaat["status"], "verified")
            self.assertEqual(len(gezien), 2)
            laatste = gezien[-1]
            self.assertEqual(laatste["files_done"], 2)
            self.assertEqual(laatste["files_total"], 2)
            self.assertEqual(laatste["percent"], 100.0)
            self.assertEqual(laatste["bytes_total"], 3_000_000)
            self.assertEqual(laatste["bytes_done"], 3_000_000)
            self.assertTrue(laatste["mbps"] > 0)
            self.assertTrue(laatste["seconds"] >= 0)
            self.assertEqual(laatste["errors"], 0)

    def test_tellers_lopen_mee_met_elk_bestand(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            kaart = maak_kaart(root, bytes_per_bestand=1_200_000)
            a, b = root / "copy-a", root / "copy-b"
            a.mkdir(); b.mkdir()
            gezien: list[dict] = []
            ingest_card(kaart, [a, b], "TEST-LOOP", "Demo shoot", health_check=False,
                        progress=gezien.append)
            self.assertEqual([stand["bytes_done"] for stand in gezien], [1_200_000, 2_400_000])


class OpdrachtregelTests(unittest.TestCase):
    def test_direct_schrijven_is_een_schakelaar_op_de_opdrachtregel(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            kaart = maak_kaart(root)
            a, b = root / "copy-a", root / "copy-b"
            a.mkdir(); b.mkdir()
            geschiedenis = root / "geschiedenis.json"
            uit = subprocess.run([sys.executable, str(WORTEL / "werdens_media_ingest.py"),
                                  "--bron", str(kaart), "--doel", str(a), str(b),
                                  "--kaart", "CLI-001", "--productie", "Cli test",
                                  "--geen-schijfcontrole", "--direct-schrijven",
                                  "--geschiedenis", str(geschiedenis)],
                                 capture_output=True, text=True, cwd=WORTEL)
            self.assertEqual(uit.returncode, 0, uit.stderr)
            resultaat = json.loads(uit.stdout)
            self.assertTrue(resultaat["direct_write"])
            self.assertEqual([regel["files"] for regel in resultaat["throughput_per_destination"]], [2, 2])


if __name__ == "__main__":
    unittest.main()
