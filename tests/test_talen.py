"""Tests voor de tweetalige teksten en de bedragen in euro en dollar."""
from __future__ import annotations

import json
import re
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from applicatie.taal import TEKSTEN, TALEN, controleer_talen, t
from klant.tarieven import bereken_kosten, kosten_csv, laad_tarieven, prijslijst_regels

WORTEL = Path(__file__).resolve().parent.parent

PLAATS = re.compile(r"\{(\w+)\}")


class TekstenTests(unittest.TestCase):
    def test_elke_tekst_staat_in_beide_talen(self):
        self.assertEqual(controleer_talen(), [])

    def test_plaatshouders_komen_in_beide_talen_overeen(self):
        problemen = []
        for sleutel, versies in TEKSTEN.items():
            if set(PLAATS.findall(versies["nl"])) != set(PLAATS.findall(versies["en"])):
                problemen.append(sleutel)
        self.assertEqual(problemen, [], f"plaatshouders wijken af: {problemen}")

    def test_een_tekst_in_een_enkele_taal(self):
        self.assertEqual(t("kop_klant", "nl"), "Klant")
        self.assertEqual(t("kop_klant", "en"), "Client")

    def test_beide_talen_naast_elkaar(self):
        self.assertEqual(t("kop_klant", "beide"), "Klant / Client")
        self.assertEqual(t("geen_waarde", "beide"), "—")

    def test_onbekende_taal_of_sleutel_wordt_gemeld(self):
        with self.assertRaises(ValueError):
            t("kop_klant", "de")
        with self.assertRaises(KeyError):
            t("bestaat_niet", "nl")

    def test_talen_lijst_klopt(self):
        self.assertEqual(TALEN, ("nl", "en", "beide"))


def archief(wortel: Path) -> Path:
    """Twee opleveringen van twee klanten, waarvan één zonder klantnaam."""
    from tests.test_rapportage import proefarchief  # hergebruik de proefopstelling

    return proefarchief(wortel)


class TweetaligRapportTests(unittest.TestCase):
    def test_engels_rapport_krijgt_engelse_koppen(self):
        from klant.rapportage import maak_rapport, verzamel
        with tempfile.TemporaryDirectory() as tmp:
            opleveringen = verzamel([archief(Path(tmp))])
            tekst = maak_rapport(opleveringen, "alles", taal="en")
            self.assertIn("# Overview of all deliveries", tekst)
            self.assertIn("- Deliveries:", tekst)
            self.assertIn("| Date | Client | Production | Card | Files | Size | Where |", tekst)
            self.assertNotIn("Opleveringen:", tekst)

    def test_beide_talen_staan_naast_elkaar(self):
        from klant.rapportage import maak_rapport, verzamel
        with tempfile.TemporaryDirectory() as tmp:
            opleveringen = verzamel([archief(Path(tmp))])
            tekst = maak_rapport(opleveringen, "klant", taal="beide")
            self.assertIn("Klant / Client: Familie Van Dijk", tekst)
            self.assertIn("Datum / Date", tekst)
            self.assertIn("Samen / Total", tekst)

    def test_zonder_klant_wordt_ook_in_het_engels_uitgelegd(self):
        from klant.rapportage import ZONDER_KLANT, maak_rapport, verzamel
        with tempfile.TemporaryDirectory() as tmp:
            opleveringen = verzamel([archief(Path(tmp))])
            tekst = maak_rapport(opleveringen, "klant", waarde=ZONDER_KLANT, taal="en")
            self.assertIn("Client: without client", tekst)
            self.assertIn("without a client name in the manifest", tekst)

    def test_kapotte_taal_wordt_gemeld(self):
        from klant.rapportage import maak_rapport
        with self.assertRaises(ValueError):
            maak_rapport([], "alles", taal="de")


class TweetaligeUploadTests(unittest.TestCase):
    def test_uploadbewijs_in_het_engels(self):
        from klant.rapportage import uploadbewijs
        from tests.test_uploadrapport import maak_kopie, maak_wachtrij, taak
        with tempfile.TemporaryDirectory() as tmp:
            wortel = Path(tmp)
            kopie = maak_kopie(wortel, "CAM-T-001", "Kade BV", "Kade")
            wachtrij = maak_wachtrij(wortel / "queue.json", [
                taak(job_id="t1", kaart="CAM-T-001", klant="Kade BV", productie="Kade",
                     status="voltooid", doel=str(kopie)),
            ])
            tekst = uploadbewijs(wachtrij, taal="en")
            self.assertIn("# Upload confirmation", tekst)
            self.assertIn("**in order**", tekst)
            self.assertIn("All files match the manifest.", tekst)
            self.assertNotIn("Kopie nu", tekst)

    def test_verzendrapport_in_het_engels(self):
        from klant.rapportage import verzendrapport
        from tests.test_uploadrapport import maak_wachtrij, taak
        with tempfile.TemporaryDirectory() as tmp:
            wortel = Path(tmp)
            wachtrij = maak_wachtrij(wortel / "queue.json", [
                taak(job_id="t2", kaart="CAM-T-002", klant="Kade BV", productie="Kade",
                     status="mislukt", fout="UploadError: geen verbinding", pogingen=3),
            ])
            tekst = verzendrapport(wachtrij, taal="en")
            self.assertIn("# Transfer report", tekst)
            self.assertIn("failed: **1**", tekst)
            self.assertIn("## Unsuccessful", tekst)
            self.assertIn("attempts: 3", tekst)

    def test_bewijs_in_beide_talen(self):
        from klant.rapportage import uploadbewijs
        from tests.test_uploadrapport import maak_kopie, maak_wachtrij, taak
        with tempfile.TemporaryDirectory() as tmp:
            wortel = Path(tmp)
            kopie = maak_kopie(wortel, "CAM-T-003", "Kade BV", "Kade")
            wachtrij = maak_wachtrij(wortel / "queue.json", [
                taak(job_id="t3", kaart="CAM-T-003", klant="Kade BV", productie="Kade",
                     status="voltooid", doel=str(kopie)),
            ])
            tekst = uploadbewijs(wachtrij, taal="beide")
            self.assertIn("# Uploadbewijs / Upload confirmation", tekst)
            self.assertIn("Kopie nu / Copy now", tekst)


class ValutaTests(unittest.TestCase):
    def test_bedragen_in_euro_en_dollar(self):
        uitslag = bereken_kosten(terabytes=2, uren=4, koers=1.1)
        self.assertEqual(uitslag["valuta"], "EUR")
        self.assertEqual(uitslag["koers"], 1.1)
        self.assertEqual(uitslag["koers_bron"], "opgegeven met --koers")
        self.assertAlmostEqual(uitslag["dollar"]["subtotaal"], round(uitslag["subtotaal"] * 1.1, 2))
        self.assertAlmostEqual(uitslag["dollar"]["totaal"], round(uitslag["totaal"] * 1.1, 2))
        for euro_post, dollar_post in zip(uitslag["posten"], uitslag["dollar"]["posten"]):
            self.assertAlmostEqual(dollar_post["bedrag"], round(euro_post["bedrag"] * 1.1, 2))

    def test_zonder_koers_geen_verzonnen_bedrag(self):
        uitslag = bereken_kosten(terabytes=1)
        self.assertIsNone(uitslag["dollar"])
        self.assertEqual(uitslag["koers_bron"], "onbekend")
        self.assertEqual(uitslag["koers"], 0.0)

    def test_koers_uit_het_tarievenbestand(self):
        with tempfile.TemporaryDirectory() as tmp:
            pad = Path(tmp) / "tarieven.json"
            pad.write_text(json.dumps({"usd_koers": 1.05, "innemen_per_tb": 100.0}), encoding="utf-8")
            tarieven = laad_tarieven(pad)
            self.assertEqual(tarieven["usd_koers"], 1.05)
            uitslag = bereken_kosten(terabytes=1, tarieven=tarieven)
            self.assertEqual(uitslag["koers_bron"], "tarieven.json")
            self.assertAlmostEqual(uitslag["posten"][0]["tarief"], 100.0)
            self.assertAlmostEqual(uitslag["dollar"]["posten"][0]["bedrag"], 105.0)

    def test_negatieve_koers_wordt_gemeld(self):
        with self.assertRaises(ValueError):
            bereken_kosten(terabytes=1, koers=-1)

    def test_csv_krijgt_kolommen_voor_de_dollar(self):
        with tempfile.TemporaryDirectory() as tmp:
            pad = Path(tmp) / "kosten.csv"
            kosten_csv(bereken_kosten(terabytes=1, koers=1.25), pad)
            tekst = pad.read_text(encoding="utf-8-sig")
            self.assertIn("Tarief (USD)", tekst)
            self.assertIn("Bedrag (USD)", tekst)
            self.assertIn("Totaal", tekst)

    def test_prijslijst_toont_beide_valuta(self):
        regels = prijslijst_regels(koers=1.1)
        self.assertTrue(any("US$" in regel for regel in regels))
        self.assertTrue(any("omgerekend in dollar" in regel for regel in regels))
        zonder = prijslijst_regels()
        self.assertFalse(any("US$" in regel for regel in zonder))
        self.assertTrue(any("geen dollarkoers" in regel for regel in zonder))

    def test_prijslijst_in_het_engels(self):
        regels = prijslijst_regels(koers=1.1, taal="en")
        self.assertTrue(any(regel.startswith("VAT —") for regel in regels))
        self.assertTrue(any("converted to dollar" in regel for regel in regels))


class OpdrachtregelTests(unittest.TestCase):
    def test_rapport_in_het_engels_vanaf_de_opdrachtregel(self):
        with tempfile.TemporaryDirectory() as tmp:
            archiefmap = archief(Path(tmp))
            uit = subprocess.run([sys.executable, str(WORTEL / "werdens_media_ingest.py"),
                                  "--rapport", "alles", "--rapport-map", str(archiefmap),
                                  "--taal", "en"],
                                 capture_output=True, text=True, cwd=WORTEL)
            self.assertEqual(uit.returncode, 0, uit.stderr)
            self.assertIn("Overview of all deliveries", uit.stdout)
            self.assertIn("| Date | Client |", uit.stdout)

    def test_prijslijst_met_koers_vanaf_de_opdrachtregel(self):
        uit = subprocess.run([sys.executable, str(WORTEL / "werdens_media_ingest.py"),
                              "--prijslijst", "--koers", "1.1"],
                             capture_output=True, text=True, cwd=WORTEL)
        self.assertEqual(uit.returncode, 0, uit.stderr)
        self.assertIn("US$", uit.stdout)

    def test_kosten_met_koers_vanaf_de_opdrachtregel(self):
        uit = subprocess.run([sys.executable, str(WORTEL / "werdens_media_ingest.py"),
                              "--kosten", "--tb", "2", "--koers", "1.1"],
                             capture_output=True, text=True, cwd=WORTEL)
        self.assertEqual(uit.returncode, 0, uit.stderr)
        uitslag = json.loads(uit.stdout)
        self.assertEqual(uitslag["koers_bron"], "opgegeven met --koers")
        self.assertAlmostEqual(uitslag["dollar"]["subtotaal"], round(uitslag["subtotaal"] * 1.1, 2))


if __name__ == "__main__":
    unittest.main()
