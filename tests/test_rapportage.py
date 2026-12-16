"""Tests voor de rapporten: per maand, jaar, klant, productie en kaart."""
from __future__ import annotations

import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from klant.rapportage import (MANIFEST, ZONDER_KLANT, lees_oplevering, maak_rapport, omvang,
                        per_klant, per_maand, totalen, verzamel)

WORTEL = Path(__file__).resolve().parent.parent


def schrijf_manifest(map_: Path, *, kaart: str, klant: str, productie: str, moment: str,
                     bestanden: list[tuple[str, int]], overgeslagen: int = 0) -> Path:
    map_.mkdir(parents=True, exist_ok=True)
    map_.joinpath(MANIFEST).write_text(json.dumps({
        "organization": "Werdens Media", "card_id": kaart, "shoot": productie.replace(" ", "_"),
        "shoot_label": productie, "client": klant, "created_utc": moment,
        "algorithm": "SHA-256",
        "files": [{"path": naam, "size": grootte, "sha256": "a" * 64} for naam, grootte in bestanden],
        "skipped_files": ["systeembestand"] * overgeslagen,
    }), encoding="utf-8")
    return map_


def proefarchief(wortel: Path) -> Path:
    schrijf_manifest(wortel / "SSD-A" / "Bruiloft_Van_Dijk" / "CAM-A-001",
                     kaart="CAM-A-001", klant="Familie Van Dijk", productie="Bruiloft Van Dijk",
                     moment="2026-12-05T09:12:00+00:00",
                     bestanden=[("A001_C001.mov", 4_000_000), ("A001_C002.mov", 6_000_000)])
    schrijf_manifest(wortel / "SSD-A" / "Bruiloft_Van_Dijk" / "CAM-A-002",
                     kaart="CAM-A-002", klant="Familie Van Dijk", productie="Bruiloft Van Dijk",
                     moment="2026-12-06T18:00:00+00:00", bestanden=[("A002_C001.mov", 2_000_000)])
    schrijf_manifest(wortel / "SSD-B" / "Kade_BV" / "CAM-B-007",
                     kaart="CAM-B-007", klant="Kade BV", productie="Reclame Kade",
                     moment="2026-11-20T12:00:00+00:00",
                     bestanden=[("B007_C001.mov", 1_000_000)], overgeslagen=2)
    schrijf_manifest(wortel / "SSD-B" / "Zonder_klant" / "CAM-C-003",
                     kaart="CAM-C-003", klant="", productie="Losse opname",
                     moment="2025-06-01T08:00:00+00:00", bestanden=[("C003_C001.mov", 500_000)])
    return wortel


class VerzamelenTests(unittest.TestCase):
    def test_verzamelen_leest_alle_opleveringen_onder_de_mappen(self):
        with tempfile.TemporaryDirectory() as tmp:
            archief = proefarchief(Path(tmp))
            gevonden = verzamel([archief / "SSD-A", archief / "SSD-B"])
            self.assertEqual(len(gevonden), 4)
            self.assertEqual([o["kaart"] for o in gevonden],
                             ["CAM-C-003", "CAM-B-007", "CAM-A-001", "CAM-A-002"])

    def test_totalen_tellen_bestanden_omvang_en_klanten(self):
        with tempfile.TemporaryDirectory() as tmp:
            archief = proefarchief(Path(tmp))
            cijfers = totalen(verzamel([archief]))
            self.assertEqual(cijfers["opleveringen"], 4)
            self.assertEqual(cijfers["bestanden"], 5)
            self.assertEqual(cijfers["bytes"], 13_500_000)
            self.assertEqual(cijfers["klanten"], 2)
            self.assertEqual(cijfers["zonder_klant"], 1)
            self.assertEqual(cijfers["kaarten"], 4)
            self.assertEqual(cijfers["overgeslagen"], 2)
            self.assertEqual(cijfers["eerste"], "01-06-2025")
            self.assertEqual(cijfers["laatste"], "06-12-2026")

    def test_groepen_op_maand_klant_productie_en_kaart(self):
        with tempfile.TemporaryDirectory() as tmp:
            archief = proefarchief(Path(tmp))
            opleveringen = verzamel([archief])
            self.assertEqual(sorted(per_maand(opleveringen)), ["2025-06", "2026-11", "2026-12"])
            klanten = per_klant(opleveringen)
            self.assertEqual(list(klanten)[0], "Familie Van Dijk")
            self.assertIn(ZONDER_KLANT, klanten)
            from klant.rapportage import per_kaart, per_productie
            self.assertEqual(len(per_productie(opleveringen)["Bruiloft Van Dijk"]), 2)
            self.assertEqual(per_kaart(opleveringen)["CAM-B-007"][0]["bytes"], 1_000_000)

    def test_map_zonder_manifest_wordt_niets_en_meldt_geen_fout(self):
        with tempfile.TemporaryDirectory() as tmp:
            leeg = Path(tmp) / "leeg"
            leeg.mkdir()
            self.assertEqual(verzamel([leeg]), [])

    def test_bestaande_map_is_vereist(self):
        with tempfile.TemporaryDirectory() as tmp:
            with self.assertRaises(ValueError):
                verzamel([Path(tmp) / "bestaat-niet"])

    def test_kapot_manifest_wordt_overgeslagen_niet_geraden(self):
        with tempfile.TemporaryDirectory() as tmp:
            wortel = Path(tmp)
            (wortel / "kapot").mkdir()
            (wortel / "kapot" / MANIFEST).write_text("{niet goed", encoding="utf-8")
            schrijf_manifest(wortel / "goed" / "CAM-D-001", kaart="CAM-D-001", klant="Kade BV",
                             productie="Test", moment="2026-01-01T00:00:00+00:00",
                             bestanden=[("x.mov", 10)])
            gevonden = verzamel([wortel])
            self.assertEqual([o["kaart"] for o in gevonden], ["CAM-D-001"])

    def test_ontbrekend_manifest_geeft_een_duidelijke_fout(self):
        with tempfile.TemporaryDirectory() as tmp:
            with self.assertRaises(ValueError) as fout:
                lees_oplevering(Path(tmp))
            self.assertIn(MANIFEST, str(fout.exception))

    def test_leesbare_omvang(self):
        self.assertEqual(omvang(900), "900 B")
        self.assertEqual(omvang(3 * 1024 ** 3), "3.0 GB")
        self.assertEqual(omvang(1024 ** 4), "1.0 TB")


class RapportTests(unittest.TestCase):
    def test_maandrapport_noemt_alleen_die_maand(self):
        with tempfile.TemporaryDirectory() as tmp:
            opleveringen = verzamel([proefarchief(Path(tmp))])
            tekst = maak_rapport(opleveringen, "maand", waarde="2026-12")
            self.assertIn("Maand: 2026-12", tekst)
            self.assertIn("CAM-A-001", tekst)
            self.assertNotIn("CAM-B-007", tekst)

    def test_klantrapport_bevat_alleen_die_klant_met_cijfers(self):
        with tempfile.TemporaryDirectory() as tmp:
            opleveringen = verzamel([proefarchief(Path(tmp))])
            tekst = maak_rapport(opleveringen, "klant", waarde="Familie Van Dijk")
            self.assertIn("Klant: Familie Van Dijk", tekst)
            self.assertIn("Opleveringen: **2**", tekst)
            self.assertIn("Samen: **11.4 MB**", tekst)
            self.assertIn("CAM-A-002", tekst)
            self.assertIn("| Waar |", tekst)
            self.assertIn("CAM-A-001", tekst)
            self.assertNotIn("CAM-B-007", tekst)

    def test_jaarrapport_groepeert_per_jaar(self):
        with tempfile.TemporaryDirectory() as tmp:
            opleveringen = verzamel([proefarchief(Path(tmp))])
            tekst = maak_rapport(opleveringen, "jaar")
            self.assertIn("Jaar: 2025", tekst)
            self.assertIn("Jaar: 2026", tekst)
            self.assertIn("Opleveringen: **3**", tekst.split("Jaar: 2026")[1])

    def test_zonder_klant_wordt_eerlijk_vermeld(self):
        with tempfile.TemporaryDirectory() as tmp:
            opleveringen = verzamel([proefarchief(Path(tmp))])
            tekst = maak_rapport(opleveringen, "klant", waarde=ZONDER_KLANT)
            self.assertIn("Klant: zonder klant", tekst)
            self.assertIn("CAM-C-003", tekst)

    def test_ontbrekende_waarde_geeft_een_duidelijke_fout(self):
        with tempfile.TemporaryDirectory() as tmp:
            opleveringen = verzamel([proefarchief(Path(tmp))])
            with self.assertRaises(ValueError) as fout:
                maak_rapport(opleveringen, "klant", waarde="Onbekende Klant")
            self.assertIn("Onbekende Klant", str(fout.exception))

    def test_onbekend_rapportsoort_wordt_gemeld(self):
        with tempfile.TemporaryDirectory() as tmp:
            opleveringen = verzamel([proefarchief(Path(tmp))])
            with self.assertRaises(ValueError):
                maak_rapport(opleveringen, "week")

    def test_leeg_archief_geeft_een_rapport_zonder_opleveringen(self):
        tekst = maak_rapport([], "alles")
        self.assertIn("Geen opleveringen gevonden.", tekst)


class OpdrachtregelTests(unittest.TestCase):
    def test_rapport_maken_vanaf_de_opdrachtregel(self):
        with tempfile.TemporaryDirectory() as tmp:
            archief = proefarchief(Path(tmp))
            uit = subprocess.run([sys.executable, str(WORTEL / "werdens_media_ingest.py"),
                                  "--rapport", "klant", "--rapport-map", str(archief / "SSD-A"),
                                  "--rapport-waarde", "Familie Van Dijk",
                                  "--rapport-uit", str(Path(tmp) / "klantrapport.md")],
                                 capture_output=True, text=True, cwd=WORTEL)
            self.assertEqual(uit.returncode, 0, uit.stderr)
            uitslag = json.loads(uit.stdout)
            self.assertEqual(uitslag["totalen"]["opleveringen"], 2)
            inhoud = Path(uitslag["rapport"]).read_text(encoding="utf-8")
            self.assertIn("Familie Van Dijk", inhoud)

    def test_zonder_map_geeft_de_opdrachtregel_uitleg(self):
        uit = subprocess.run([sys.executable, str(WORTEL / "werdens_media_ingest.py"),
                              "--rapport", "alles"], capture_output=True, text=True, cwd=WORTEL)
        self.assertEqual(uit.returncode, 2)
        self.assertIn("--rapport-map", uit.stderr)

    def test_onbekende_klant_geeft_een_fout_zonder_rapport(self):
        with tempfile.TemporaryDirectory() as tmp:
            archief = proefarchief(Path(tmp))
            uit = subprocess.run([sys.executable, str(WORTEL / "werdens_media_ingest.py"),
                                  "--rapport", "klant", "--rapport-map", str(archief),
                                  "--rapport-waarde", "Bestaat Niet"],
                                 capture_output=True, text=True, cwd=WORTEL)
            self.assertEqual(uit.returncode, 2)
            self.assertIn("Bestaat Niet", uit.stderr)

    def test_ingest_zet_de_klant_in_het_manifest(self):
        from werdens_media_ingest import ingest_card
        with tempfile.TemporaryDirectory() as tmp:
            wortel = Path(tmp)
            kaart = wortel / "kaart"
            kaart.mkdir()
            kaart.joinpath("clip.mov").write_bytes(b"beeld" * 400)
            a, b = wortel / "a", wortel / "b"
            a.mkdir(); b.mkdir()
            uitslag = ingest_card(kaart, [a, b], "CAM-E-001", "Testproductie",
                                  health_check=False, client="Kade BV")
            manifest = json.loads(Path(uitslag["destinations"][0], MANIFEST).read_text(encoding="utf-8"))
            self.assertEqual(manifest["client"], "Kade BV")
            oplevering = lees_oplevering(uitslag["destinations"][0])
            self.assertEqual(oplevering["klant"], "Kade BV")


if __name__ == "__main__":
    unittest.main()
