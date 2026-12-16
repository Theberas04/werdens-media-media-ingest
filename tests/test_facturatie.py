"""Tests voor het klantoverzicht en het klaarzetten van werk voor de administratie."""
from __future__ import annotations

import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from klant.rapportage import boekhouding_csv, facturatie_csv, facturatie_regels, klantoverzicht, verzamel
from klant.tarieven import TARIEVEN
from tests.test_rapportage import proefarchief

WORTEL = Path(__file__).resolve().parent.parent


def archief(wortel: Path) -> Path:
    return proefarchief(wortel)


class FacturatieRegelsTests(unittest.TestCase):
    def test_regels_per_klant_en_maand(self):
        with tempfile.TemporaryDirectory() as tmp:
            opleveringen = verzamel([archief(Path(tmp))])
            regels = facturatie_regels(opleveringen)
            self.assertEqual(len(regels), 3)
            eerste = regels[0]
            self.assertEqual(eerste["klant"], "Familie Van Dijk")
            self.assertEqual(eerste["maand"], "2026-12")
            self.assertEqual(eerste["opleveringen"], 2)
            self.assertEqual(eerste["kaarten"], 2)
            self.assertEqual(len(eerste["posten"]), 3)

    def test_bedragen_kloppen_met_de_tarieven(self):
        with tempfile.TemporaryDirectory() as tmp:
            opleveringen = verzamel([archief(Path(tmp))])
            regel = [r for r in facturatie_regels(opleveringen)
                     if r["klant"] == "Familie Van Dijk"][0]
            tb = round((4_000_000 + 6_000_000 + 2_000_000) / 1024 ** 4, 3)
            self.assertAlmostEqual(regel["tb"], tb)
            verwacht = round(tb * (TARIEVEN["innemen_per_tb"] + TARIEVEN["archiveren_per_tb"]
                                   + TARIEVEN["uploaden_per_tb"]), 2)
            self.assertAlmostEqual(regel["subtotaal"], verwacht)
            self.assertAlmostEqual(regel["btw"], round(verwacht * 0.21, 2))
            self.assertAlmostEqual(regel["totaal"], round(regel["subtotaal"] + regel["btw"], 2))

    def test_betaaltermijn_uit_de_tarieven(self):
        with tempfile.TemporaryDirectory() as tmp:
            opleveringen = verzamel([archief(Path(tmp))])
            regels = facturatie_regels(opleveringen, tarieven={**TARIEVEN, "betaaltermijn_dagen": 30.0})
            self.assertTrue(all(regel["betaaltermijn_dagen"] == 30 for regel in regels))

    def test_klant_zonder_naam_krijgt_geen_verzonnen_factuurregel(self):
        with tempfile.TemporaryDirectory() as tmp:
            opleveringen = verzamel([archief(Path(tmp))])
            klanten = {regel["klant"] for regel in facturatie_regels(opleveringen)}
            self.assertIn("zonder klant", klanten)


class KlantoverzichtTests(unittest.TestCase):
    def test_overzicht_noemt_de_klant_en_de_bedragen(self):
        with tempfile.TemporaryDirectory() as tmp:
            opleveringen = verzamel([archief(Path(tmp))])
            tekst = klantoverzicht(opleveringen)
            self.assertIn("# Klantoverzicht", tekst)
            self.assertIn("| Klant | Maand | Opleveringen | Kaarten | TB |", tekst)
            self.assertIn("Familie Van Dijk", tekst)
            self.assertIn("Te betalen binnen 14 dagen", tekst)
            regel = [r for r in facturatie_regels(opleveringen) if r["klant"] == "Familie Van Dijk"][0]
            self.assertIn(f"{regel['subtotaal']:.2f}", tekst)
            self.assertIn(f"{regel['totaal']:.2f}", tekst)
            self.assertNotIn("<function", tekst)

    def test_overzicht_met_dollarkoers(self):
        with tempfile.TemporaryDirectory() as tmp:
            opleveringen = verzamel([archief(Path(tmp))])
            tekst = klantoverzicht(opleveringen, koers=1.08)
            regel = [r for r in facturatie_regels(opleveringen) if r["klant"] == "Familie Van Dijk"][0]
            self.assertIn(f"{regel['totaal']:.2f} ({regel['totaal'] * 1.08:.2f} US$)", tekst)
            self.assertNotIn("<function", tekst)

    def test_overzicht_in_het_engels(self):
        with tempfile.TemporaryDirectory() as tmp:
            opleveringen = verzamel([archief(Path(tmp))])
            tekst = klantoverzicht(opleveringen, taal="en")
            self.assertIn("# Client overview", tekst)
            self.assertIn("Payable within 14 days", tekst)

    def test_lege_map_geeft_een_leeg_overzicht(self):
        tekst = klantoverzicht([])
        self.assertIn("# Klantoverzicht", tekst)
        self.assertIn("Geen opleveringen gevonden.", tekst)

    def test_grens_wordt_genoemd(self):
        with tempfile.TemporaryDirectory() as tmp:
            opleveringen = verzamel([archief(Path(tmp))])
            tekst = klantoverzicht(opleveringen)
            self.assertIn("uren op locatie en voorrijkosten staan niet in het manifest",
                          tekst.replace("Uren", "uren"))


class KlaarzettenTests(unittest.TestCase):
    def test_facturatie_csv_heeft_een_regel_per_post(self):
        with tempfile.TemporaryDirectory() as tmp:
            wortel = Path(tmp)
            opleveringen = verzamel([archief(wortel)])
            pad = facturatie_csv(wortel / "administratie" / "facturatie.csv", opleveringen)
            ruw = pad.read_bytes()
            self.assertTrue(ruw.startswith(b"\xef\xbb\xbf"), "UTF-8 met BOM voor Excel")
            tekst = pad.read_text(encoding="utf-8-sig")
            regels = [regel for regel in tekst.splitlines() if regel.strip()]
            self.assertEqual(len(regels), 1 + 3 * 3)
            self.assertIn("Familie Van Dijk", tekst)
            self.assertIn("Innemen van kaarten", tekst)
            self.assertIn("Klant;Maand;Opleveringen;Kaarten;TB;Dienst;Tarief;Bedrag;Btw;Totaal;"
                          "Betaaltermijn (dagen)", tekst)
            regel = [r for r in facturatie_regels(opleveringen) if r["klant"] == "Familie Van Dijk"][0]
            self.assertIn(f"{regel['posten'][0]['tarief']:.2f};{regel['posten'][0]['bedrag']:.2f}",
                          tekst)
            self.assertIn(f"{regel['totaal']:.2f};14", tekst)

    def test_boekhouding_csv_bevat_de_kenmerken_en_totaalregels(self):
        with tempfile.TemporaryDirectory() as tmp:
            wortel = Path(tmp)
            opleveringen = verzamel([archief(wortel)])
            pad = boekhouding_csv(wortel / "boekhouding.csv", opleveringen)
            tekst = pad.read_text(encoding="utf-8-sig")
            self.assertIn("Klant;Periode;Omschrijving;Aantal;Eenheid;Tarief;Bedrag;Btw%;Btw;Totaal;"
                          "Betaaltermijn (dagen)", tekst)
            self.assertTrue(tekst.count("Totaal Familie Van Dijk") == 1)
            self.assertIn("21;", tekst)

    def test_engelse_csv_gebruikt_engelse_koppen(self):
        with tempfile.TemporaryDirectory() as tmp:
            wortel = Path(tmp)
            opleveringen = verzamel([archief(wortel)])
            pad = facturatie_csv(wortel / "facturatie-en.csv", opleveringen, taal="en")
            tekst = pad.read_text(encoding="utf-8-sig")
            self.assertIn("Client;Month;Deliveries;Cards;TB;Service", tekst)
            self.assertIn("Card ingest", tekst)


class OpdrachtregelTests(unittest.TestCase):
    def test_klantoverzicht_vanaf_de_opdrachtregel(self):
        with tempfile.TemporaryDirectory() as tmp:
            archiefmap = archief(Path(tmp))
            uit = subprocess.run([sys.executable, str(WORTEL / "werdens_media_ingest.py"),
                                  "--klantoverzicht", "--rapport-map", str(archiefmap)],
                                 capture_output=True, text=True, cwd=WORTEL)
            self.assertEqual(uit.returncode, 0, uit.stderr)
            self.assertIn("Klantoverzicht", uit.stdout)
            self.assertIn("Familie Van Dijk", uit.stdout)

    def test_facturatie_en_boekhouding_in_een_keer(self):
        with tempfile.TemporaryDirectory() as tmp:
            wortel = Path(tmp)
            archiefmap = archief(wortel)
            uit = subprocess.run([sys.executable, str(WORTEL / "werdens_media_ingest.py"),
                                  "--klantoverzicht", "--rapport-map", str(archiefmap),
                                  "--facturatie-csv", str(wortel / "f.csv"),
                                  "--boekhouding", str(wortel / "b.csv"),
                                  "--betaaltermijn", "30", "--rapport-uit", str(wortel / "overzicht.md")],
                                 capture_output=True, text=True, cwd=WORTEL)
            self.assertEqual(uit.returncode, 0, uit.stderr)
            uitslag = json.loads(uit.stdout)
            self.assertTrue(Path(uitslag["facturatie_csv"]).is_file())
            self.assertTrue(Path(uitslag["boekhouding"]).is_file())
            overzicht = Path(uitslag["klantoverzicht"]).read_text(encoding="utf-8")
            self.assertIn("Te betalen binnen 30 dagen", overzicht)

    def test_zonder_map_geeft_de_opdrachtregel_uitleg(self):
        uit = subprocess.run([sys.executable, str(WORTEL / "werdens_media_ingest.py"),
                              "--klantoverzicht"], capture_output=True, text=True, cwd=WORTEL)
        self.assertEqual(uit.returncode, 2)
        self.assertIn("--rapport-map", uit.stderr)


if __name__ == "__main__":
    unittest.main()
