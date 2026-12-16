"""Tests voor het afleverbewijs (PDF), de hashlijst (CSV) en het schermafbeeld in het bewijs."""
from __future__ import annotations

import csv
import tempfile
import unittest
from pathlib import Path

import werdens_media_ingest as ingest
from klant.delivery_report import bewijs_bij_ingest, hashlijst_csv

try:
    import PIL  # noqa: F401

    HEEFT_PILLOW = True
except Exception:  # pragma: no cover - hangt van de omgeving af
    HEEFT_PILLOW = False


def maak_ingest(root: Path) -> dict:
    bron = root / "card"
    bron.mkdir()
    for naam, grootte in (("clip01.mov", 400_000), ("clip02.mov", 250_000)):
        (bron / naam).write_bytes(b"beeld" * (grootte // 5))
    a, b = root / "a", root / "b"
    a.mkdir()
    b.mkdir()
    return ingest.ingest_card(bron, [a, b], "CAM-A-001", "Bruiloft Van Dijk", health_check=False)


class HashlijstTests(unittest.TestCase):
    def test_csv_bevat_alle_bestanden_en_de_kolommen(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            resultaat = maak_ingest(root)
            pad = hashlijst_csv(resultaat, root / "uit" / "hashlijst.csv")
            ruw = pad.read_bytes()
            self.assertTrue(ruw.startswith(b"\xef\xbb\xbf"), "Excel opent UTF-8 met BOM het beste")
            regels = list(csv.DictReader(pad.read_text(encoding="utf-8-sig").splitlines(),
                                         delimiter=";"))
            self.assertEqual(len(regels), resultaat["file_count"])
            self.assertEqual({regel["bestand"] for regel in regels}, {"clip01.mov", "clip02.mov"})
            for regel in regels:
                self.assertEqual(regel["kaart_id"], "CAM-A-001")
                self.assertEqual(len(regel["sha256"]), 64)
                self.assertEqual(regel["status"], "gecontroleerd")

    def test_csv_markeert_mislukte_bestanden(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            resultaat = maak_ingest(root)
            resultaat["failed_files"] = [{"path": "kapot.mov", "reason": "kaart viel weg"}]
            pad = hashlijst_csv(resultaat, root / "hashlijst.csv")
            inhoud = pad.read_text(encoding="utf-8-sig")
            self.assertIn("kapot.mov", inhoud)
            self.assertIn("mislukt", inhoud)


class AfleverbewijsTests(unittest.TestCase):
    def test_bewijspaden_werken_ook_zonder_resultaatvenster(self):
        """In de zelfstandige testmodus is het resultaatvenster er niet; het bewijs moet toch werken."""
        bron = (Path(__file__).resolve().parents[1] / "applicatie/dashboard_ui.py").read_text(encoding="utf-8")
        self.assertIn('houder = getattr(self, "ingest_result", None)', bron)

    def test_pdf_is_geldig_en_bevat_de_gegevens(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            resultaat = maak_ingest(root)
            pad = bewijs_bij_ingest(resultaat, root / "bewijs", ontvanger="Familie Van Dijk")
            pdf = Path(pad["pdf"]).read_bytes()
            self.assertTrue(pdf.startswith(b"%PDF-1.4"))
            self.assertTrue(pdf.rstrip().endswith(b"%%EOF"))
            paginas = pdf.count(b"/Type /Page") - pdf.count(b"/Type /Pages")
            self.assertGreaterEqual(paginas, 2)
            for verwacht in (b"CAM-A-001", b"clip01.mov", b"Handtekening ontvanger",
                             b"Familie Van Dijk", b"SHA-256"):
                self.assertIn(verwacht, pdf)
            self.assertTrue(Path(pad["csv"]).is_file())

    def test_bewijs_noemt_waarschuwingen_en_onvolledige_lezingen(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            resultaat = maak_ingest(root)
            resultaat["warnings"] = ["Trage kaart gemeten: 12.0 MB/s."]
            resultaat["failed_files"] = [{"path": "kapot.mov", "reason": "leesfout"}]
            pad = bewijs_bij_ingest(resultaat, root / "bewijs")
            pdf = Path(pad["pdf"]).read_bytes()
            self.assertIn("Trage kaart".encode("latin-1"), pdf)
            self.assertIn(b"kapot.mov", pdf)

    def test_zonder_afbeelding_blijft_het_bewijs_kloppen(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            resultaat = maak_ingest(root)
            ontbrekend = root / "bestaat-niet.png"
            pad = bewijs_bij_ingest(resultaat, root / "bewijs", schermafdruk=ontbrekend)
            pdf = Path(pad["pdf"]).read_bytes()
            self.assertIn(b"kon niet in dit bewijs worden opgenomen", pdf)

    @unittest.skipUnless(HEEFT_PILLOW, "Pillow is hier niet geinstalleerd")
    def test_schermafdruk_komt_in_het_bewijs(self):
        from PIL import Image

        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            resultaat = maak_ingest(root)
            beeld = root / "resultaat.png"
            Image.new("RGB", (640, 400), (28, 92, 92)).save(beeld)
            pad = bewijs_bij_ingest(resultaat, root / "bewijs", schermafdruk=beeld)
            pdf = Path(pad["pdf"]).read_bytes()
            self.assertIn(b"/Subtype /Image", pdf)
            self.assertIn(b"DCTDecode", pdf)
            self.assertNotIn(b"kon niet in dit bewijs worden opgenomen", pdf)


class BewijsMapTests(unittest.TestCase):
    """Het bewijs mag nooit in de map met het manifest komen."""

    def test_bijwerken_van_een_verdwenen_venster_faalt_niet(self):
        """Het tekstvak kan weg zijn (schermafdrukmodus); dat mag geen fout geven."""
        from applicatie import dashboard_ui
        class Klas:
            def __init__(self):
                class Houder:
                    pass

                houder = Houder()

                class StukVak:
                    def configure(self, **_kw):
                        raise RuntimeError("invalid command name")

                houder.text_widget = StukVak()
                self.ingest_result = houder
                self.ingest_result_text = ""

        klas = Klas()
        dashboard_ui.MediaIngestDashboard._toon_bewijspaden(
            klas, {"pdf": "C:/bewijs.pdf", "csv": "C:/hash.csv"})
        self.assertIn("C:/bewijs.pdf", klas.ingest_result_text)


    class NepDashboard:
        def __init__(self, ingesteld: str = "", doelen: list[str] | None = None):
            self.settings = {"delivery_folder": ingesteld}
            self.last_ingest = {"destinations": doelen or []} if doelen else None

        def get(self, sleutel):
            return self.settings.get(sleutel, "")

    def test_ingestelde_map_wint(self):
        from applicatie import dashboard_ui
        class MetMap(BewijsMapTests.NepDashboard):
            def __init__(self, pad):
                self.settings = {"delivery_folder": str(pad)}
                self.last_ingest = {"destinations": ["/mnt/ssd/Draaidag/KAART"]}

        with tempfile.TemporaryDirectory() as tmp:
            dashboard = MetMap(tmp)
            self.assertEqual(dashboard_ui.MediaIngestDashboard._bewijs_map(dashboard), Path(tmp))

    def test_terugval_ligt_naast_de_productiemap(self):
        from applicatie import dashboard_ui
        dashboard = BewijsMapTests.NepDashboard(
            doelen=["/mnt/ssd/Draaidag 5/KAART-5", "/mnt/ssd2/Draaidag 5/KAART-5"])
        uitkomst = dashboard_ui.MediaIngestDashboard._bewijs_map(dashboard)
        self.assertEqual(uitkomst, Path("/mnt/ssd/Draaidag 5/Bewijs"))
        self.assertNotIn("KAART-5", str(uitkomst))

    def test_zonder_ingest_geen_map(self):
        from applicatie import dashboard_ui
        dashboard = BewijsMapTests.NepDashboard()
        self.assertIsNone(dashboard_ui.MediaIngestDashboard._bewijs_map(dashboard))


if __name__ == "__main__":
    unittest.main()
