"""Tests voor de hercontrole-planning: welke kopieën zijn aan een nieuwe controle toe."""
from __future__ import annotations

import json
import subprocess
import sys
import tempfile
import unittest
from datetime import datetime, timedelta, timezone
from pathlib import Path

from werdens_media_ingest import verificatie_planning

WORTEL = Path(__file__).resolve().parent.parent


def schrijf_manifest(moeder: Path, *, dagen_oud: int, kaart: str = "CAM-A-001",
                     productie: str = "Bruiloft Van Dijk") -> Path:
    map_ = moeder / kaart
    map_.mkdir(parents=True, exist_ok=True)
    moment = datetime.now(timezone.utc) - timedelta(days=dagen_oud)
    (map_ / "WERDENS_MEDIA_SHA256.json").write_text(json.dumps({
        "organization": "Werdens Media",
        "product": "Werdens Media Media Ingest",
        "card_id": kaart,
        "shoot": productie,
        "created_utc": moment.isoformat(),
        "algorithm": "SHA-256",
        "files": [{"path": "clip01.mov", "size": 12, "sha256": "a" * 64}],
    }), encoding="utf-8")
    return map_


class VerificatieplanningTests(unittest.TestCase):
    def test_alleen_oude_kopieen_staan_op_de_lijst(self):
        with tempfile.TemporaryDirectory() as tmp:
            schrijf_manifest(Path(tmp), dagen_oud=90, kaart="CAM-A-001")
            schrijf_manifest(Path(tmp), dagen_oud=3, kaart="CAM-B-002")
            uitslag = verificatie_planning([tmp], dagen=30)
            self.assertEqual(uitslag["gevonden"], 2)
            self.assertEqual(uitslag["aantal"], 1)
            self.assertEqual(uitslag["te_controleren"][0]["kaart"], "CAM-A-001")
            self.assertEqual(uitslag["te_controleren"][0]["leeftijd_dagen"], 90)
            self.assertEqual(uitslag["te_controleren"][0]["bestanden"], 1)

    def test_oudste_eerst(self):
        with tempfile.TemporaryDirectory() as tmp:
            schrijf_manifest(Path(tmp), dagen_oud=40, kaart="CAM-A-001")
            schrijf_manifest(Path(tmp), dagen_oud=200, kaart="CAM-B-002")
            schrijf_manifest(Path(tmp), dagen_oud=60, kaart="CAM-C-003")
            kaarten = [regel["kaart"] for regel in verificatie_planning([tmp], dagen=30)["te_controleren"]]
            self.assertEqual(kaarten, ["CAM-B-002", "CAM-C-003", "CAM-A-001"])

    def test_manifest_in_de_map_zelf_telt_ook_mee(self):
        with tempfile.TemporaryDirectory() as tmp:
            schrijf_manifest(Path(tmp), dagen_oud=100, kaart="CAM-D-004")
            manifest = Path(tmp) / "CAM-D-004" / "WERDENS_MEDIA_SHA256.json"
            (Path(tmp) / "WERDENS_MEDIA_SHA256.json").write_text(
                manifest.read_text(encoding="utf-8"), encoding="utf-8")
            uitslag = verificatie_planning([tmp], dagen=30)
            self.assertEqual(uitslag["aantal"], 2)

    def test_lege_of_ontbrekende_map_wordt_gemeld(self):
        with tempfile.TemporaryDirectory() as tmp:
            uitslag = verificatie_planning([tmp, Path(tmp) / "bestaat-niet"], dagen=30)
            self.assertEqual(uitslag["aantal"], 0)
            self.assertEqual(len(uitslag["overgeslagen"]), 2)
            self.assertTrue(any("geen manifest" in regel for regel in uitslag["overgeslagen"]))
            self.assertTrue(any("geen bestaande map" in regel for regel in uitslag["overgeslagen"]))

    def test_kapot_manifest_wordt_overgeslagen_met_reden(self):
        with tempfile.TemporaryDirectory() as tmp:
            map_ = Path(tmp) / "CAM-E-005"
            map_.mkdir(parents=True)
            (map_ / "WERDENS_MEDIA_SHA256.json").write_text("{niet goed", encoding="utf-8")
            uitslag = verificatie_planning([tmp], dagen=30)
            self.assertEqual(uitslag["aantal"], 0)
            self.assertTrue(any("niet te lezen" in regel for regel in uitslag["overgeslagen"]))

    def test_manifest_zonder_datum_gebruikt_de_bestandsdatum(self):
        with tempfile.TemporaryDirectory() as tmp:
            map_ = schrijf_manifest(Path(tmp), dagen_oud=0, kaart="CAM-F-006")
            (map_ / "WERDENS_MEDIA_SHA256.json").write_text(json.dumps(
                {"algorithm": "SHA-256", "files": []}), encoding="utf-8")
            uitslag = verificatie_planning([tmp], dagen=30)
            self.assertEqual(uitslag["aantal"], 0)

    def test_opdrachtregel_print_de_lijst(self):
        with tempfile.TemporaryDirectory() as tmp:
            schrijf_manifest(Path(tmp), dagen_oud=120, kaart="CAM-G-007")
            uit = subprocess.run([sys.executable, str(WORTEL / "werdens_media_ingest.py"),
                                  "--verificatieplanning", tmp, "--dagen", "30"],
                                 capture_output=True, text=True, cwd=WORTEL)
            self.assertEqual(uit.returncode, 0, uit.stderr)
            uitslag = json.loads(uit.stdout)
            self.assertEqual(uitslag["aantal"], 1)
            self.assertEqual(uitslag["te_controleren"][0]["kaart"], "CAM-G-007")

    def test_verificatieplanning_gaat_niet_samen_met_een_ingest(self):
        uit = subprocess.run([sys.executable, str(WORTEL / "werdens_media_ingest.py"),
                              "--verificatieplanning", "/tmp", "--bron", "/tmp"],
                             capture_output=True, text=True, cwd=WORTEL)
        self.assertEqual(uit.returncode, 2)
        self.assertIn("gaat niet samen", uit.stderr)


if __name__ == "__main__":
    unittest.main()
