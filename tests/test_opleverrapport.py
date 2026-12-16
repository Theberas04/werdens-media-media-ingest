"""Tests voor groep H van het 250-boek (opties 121-137): rapportage en oplevering.

Elke test controleert dat de functie echt werk levert: een geldige PDF met de
gegevens erin, een spreadsheet die Excel goed opent, of een tekstbestand dat op
het opgegeven pad staat. Waar de functie doorgeeft aan `bewijsstukken.py` of
`rapportage.py`, controleert de test dat het bestand er inderdaad komt.
"""
from __future__ import annotations

import csv
import tempfile
import unittest
from datetime import datetime, timezone
from pathlib import Path

from klant import opleverrapport
def geldige_pdf(pad: str | Path) -> bytes:
    data = Path(pad).read_bytes()
    assert data.startswith(b"%PDF-1.4"), "geen geldige PDF-kop"
    assert data.rstrip().endswith(b"%%EOF"), "geen geldig PDF-einde"
    return data


def oplevering(klant: str, moment: datetime, kaart: str = "C001", bytes_: int = 1000) -> dict:
    """Een oplevering zoals `rapportage.py` die uit een manifest leest."""
    return {"map": f"/media/{klant}/{kaart}", "klant": klant, "productie": "Doc",
            "kaart": kaart, "moment": moment, "bestanden": 5, "bytes": bytes_,
            "overgeslagen": 0, "mislukt": 0}


class HuisstijlTest(unittest.TestCase):
    """121, 122, 123, 137 — het gestijlde rapport en de samenvattingen."""

    GEGEVENS = {
        "datum": "2026-12-16", "klant": "NOS", "productie": "Documentaire",
        "kaarten": [
            {"kaart": "CAM-A-001", "bestanden": 120, "bytes": 2_000_000_000,
             "status": "gecontroleerd"},
            {"kaart": "CAM-B-002", "bestanden": 80, "bytes": 1_000_000_000,
             "status": "gecontroleerd"},
        ],
    }

    def test_eigen_huisstijl_levert_een_geldige_pdf_met_het_merk(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            pad = opleverrapport.rapport_eigen_huisstijl(
                self.GEGEVENS, Path(tmp) / "rapport.pdf")
            pdf = geldige_pdf(pad)
            self.assertIn(b"Werdens Media", pdf)
            self.assertIn(b"CAM-A-001", pdf)
            self.assertIn(b"#10243E", pdf)

    def test_klantstijl_zet_de_klant_in_de_pdf(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            pad = opleverrapport.rapport_klantstijl(
                self.GEGEVENS, Path(tmp) / "klant.pdf", klant="NOS")
            pdf = geldige_pdf(pad)
            self.assertIn(b"NOS", pdf)
            self.assertIn(b"huisstijl", pdf)

    def test_klantstijl_zonder_klant_zegt_dat_het_eigen_stijl_is(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            gegevens = {k: v for k, v in self.GEGEVENS.items() if k != "klant"}
            pad = opleverrapport.rapport_klantstijl(gegevens, Path(tmp) / "eigen.pdf")
            self.assertIn(b"eigen huisstijl", geldige_pdf(pad))

    def test_samenvatting_een_pagina_is_geldig(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            pad = opleverrapport.samenvatting_een_pagina(
                self.GEGEVENS, Path(tmp) / "kort.pdf")
            pdf = geldige_pdf(pad)
            self.assertIn(b"Samenvatting", pdf)
            self.assertIn(b"Documentaire", pdf)

    def test_voorblad_telt_de_draaidag(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            pad = opleverrapport.voorblad_samenvatting(
                self.GEGEVENS, Path(tmp) / "voorblad.pdf")
            pdf = geldige_pdf(pad)
            self.assertIn(b"Voorblad", pdf)
            self.assertIn(b"Kaarten: 2", pdf)
            self.assertIn(b"Handtekening", pdf)


class DoorgeefTest(unittest.TestCase):
    """125, 126, 127, 132, 136 — doorgegeven aan bewijsstukken.py."""

    def test_leveringsnota_maakt_een_pdf(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            gegevens = {
                "klant": "NOS", "productie": "Doc", "datum": "2026-12-16",
                "regels": [{"omschrijving": "SSD met media", "aantal": 1, "eenheid": "stuk"}],
            }
            pad = opleverrapport.leveringsnota(gegevens, Path(tmp) / "nota.pdf",
                                               ontvanger="Regie")
            pdf = geldige_pdf(pad)
            self.assertIn(b"Leveringsnota", pdf)
            self.assertIn(b"SSD met media", pdf)

    def test_schijflabel_generator_schrijft_een_label(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            pad = opleverrapport.schijflabel_generator(
                {"naam": "SSD-A", "inhoud": "Bruiloft", "datum": "2026-12-16"},
                Path(tmp) / "label.txt")
            tekst = pad.read_text(encoding="utf-8")
            self.assertIn("SCHIJFLABEL", tekst)
            self.assertIn("SSD-A", tekst)

    def test_qr_label_bevat_zowel_het_label_als_het_qr_blok(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            pad = opleverrapport.qr_label(
                {"schijf": "SSD-A", "kaart": "CAM-A-001"}, Path(tmp) / "qr.txt")
            tekst = pad.read_text(encoding="utf-8")
            self.assertIn("SCHIJFLABEL", tekst)
            self.assertIn("kaart=CAM-A-001", tekst)
            self.assertIn("\u2588\u2588", tekst)

    def test_fotorapport_schrijft_naar_het_opgegeven_pad(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            fotos = [{"bestand": "IMG_1.jpg", "camera": "A7IV", "keuze": "ja"}]
            pad = opleverrapport.fotorapport(fotos, Path(tmp) / "foto.md", productie="Portret")
            tekst = pad.read_text(encoding="utf-8")
            self.assertIn("Fotorapport", tekst)
            self.assertIn("IMG_1.jpg", tekst)

    def test_uitzonderingenrapport_schrijft_naar_het_opgegeven_pad(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            uitzonderingen = [{"kaart": "CAM-A", "bestand": "kapot.mov", "reden": "leesfout"}]
            pad = opleverrapport.uitzonderingenrapport(
                uitzonderingen, Path(tmp) / "uitz.md", periode="week 51")
            tekst = pad.read_text(encoding="utf-8")
            self.assertIn("Uitzonderingen: **1**", tekst)
            self.assertIn("leesfout", tekst)


class OverzichtTest(unittest.TestCase):
    """128 en 135 — doorgegeven aan rapportage.py."""

    OPLEVERINGEN = [
        oplevering("NOS", datetime(2026, 12, 1, 10, 0, tzinfo=timezone.utc), "C001"),
        oplevering("NOS", datetime(2026, 12, 2, 10, 0, tzinfo=timezone.utc), "C002", 2000),
        oplevering("Ziggo", datetime(2025, 11, 5, 10, 0, tzinfo=timezone.utc), "C009", 3000),
    ]

    def test_maandoverzicht_groepeert_per_maand(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            pad = opleverrapport.maandoverzicht(self.OPLEVERINGEN, Path(tmp) / "maand.md")
            tekst = pad.read_text(encoding="utf-8")
            self.assertIn("2026-12", tekst)
            self.assertIn("NOS", tekst)

    def test_jaaroverzicht_noemt_de_jaren(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            pad = opleverrapport.jaaroverzicht(self.OPLEVERINGEN, Path(tmp) / "jaar.md")
            tekst = pad.read_text(encoding="utf-8")
            self.assertIn("2026", tekst)
            self.assertIn("2025", tekst)


class UploadTest(unittest.TestCase):
    """130 en 131 — bewijs van upload en verzendrapport."""

    def _wachtrij(self, tmp: str) -> Path:
        pad = Path(tmp) / "wachtrij.json"
        pad.write_text(
            '{"jobs": [{"id": "1", "status": "voltooid", "card_id": "CAM-A-001",'
            ' "shoot": "Doc", "bytes": 1000, "files": 5,'
            ' "completed_utc": "2026-12-16T10:00:00+00:00"}]}',
            encoding="utf-8")
        return pad

    def test_bewijs_van_upload_noemt_de_kaart(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            pad = opleverrapport.bewijs_van_upload(
                self._wachtrij(tmp), Path(tmp) / "upload.md")
            tekst = pad.read_text(encoding="utf-8")
            self.assertIn("CAM-A-001", tekst)
            self.assertTrue(tekst.startswith("# "))

    def test_verzendrapport_noemt_de_kaart_en_het_doel(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            pad = opleverrapport.verzendrapport(
                self._wachtrij(tmp), Path(tmp) / "verzend.md")
            tekst = pad.read_text(encoding="utf-8")
            self.assertIn("CAM-A-001", tekst)
            self.assertIn("Verzendrapport", tekst)


class CombinatieTest(unittest.TestCase):
    """133 — PDF en spreadsheet in één handeling."""

    def test_levert_zowel_een_pdf_als_een_spreadsheet(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            koppen = ["kaart", "bestanden", "omvang"]
            rijen = [["CAM-A-001", "120", "2.0 GB"], ["CAM-B-002", "80", "1.0 GB"]]
            uit = opleverrapport.rapport_pdf_en_spreadsheet(
                "Oplevering", koppen, rijen, Path(tmp) / "lever", bestandsnaam="oplevering")
            self.assertTrue(Path(uit["pdf"]).is_file())
            self.assertTrue(Path(uit["spreadsheet"]).is_file())
            geldige_pdf(uit["pdf"])
            ruw = Path(uit["spreadsheet"]).read_bytes()
            self.assertTrue(ruw.startswith(b"\xef\xbb\xbf"), "Excel wil UTF-8 met BOM")
            regels = list(csv.DictReader(
                Path(uit["spreadsheet"]).read_text(encoding="utf-8-sig").splitlines(),
                delimiter=";"))
            self.assertEqual(len(regels), 2)
            self.assertEqual(regels[0]["kaart"], "CAM-A-001")


class VersturenTest(unittest.TestCase):
    """134 — automatisch klaarzetten voor verzending."""

    def test_zet_het_rapport_in_het_postvak_en_logt_de_verzending(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            gegevens = {"titel": "Oplevering NOS", "klant": "NOS",
                        "productie": "Doc", "kaarten": [
                            {"kaart": "CAM-A-001", "bestanden": 5, "bytes": 1000}]}
            uit = opleverrapport.automatisch_versturen(
                gegevens, tmp, ontvanger="klant@nos.nl")
            self.assertTrue(Path(uit["bestand"]).is_file())
            self.assertIn("NOS", Path(uit["bestand"]).read_text(encoding="utf-8"))
            log = Path(uit["log"])
            self.assertTrue(log.is_file())
            regel = log.read_text(encoding="utf-8").splitlines()[-1]
            self.assertIn("klant@nos.nl", regel)
            self.assertEqual(uit["onderwerp"], "Oplevering NOS")


class BeschrijfTest(unittest.TestCase):
    def test_beschrijf_noemt_alle_vijftien_opties(self) -> None:
        tekst = opleverrapport.beschrijf()
        for nummer, omschrijving, functie in opleverrapport.OPTIES:
            self.assertIn(str(nummer), tekst)
            self.assertIn(omschrijving, tekst)
            self.assertIn(functie, tekst)
        self.assertEqual(len(opleverrapport.OPTIES), 15)


if __name__ == "__main__":
    unittest.main()
