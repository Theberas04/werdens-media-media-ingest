"""Tests voor groep J (500-boek 181-200): rapporten en bewijsstukken.

Elke test controleert dat de functie echt werk levert: een geldige PDF, een
spreadsheet die Excel goed opent, een tekstblok met de gegevens erin, of een
controlesom die klopt met `hashlib`.
"""
from __future__ import annotations

import csv
import hashlib
import tempfile
import unittest
from pathlib import Path

from klant import bewijsstukken
def geldige_pdf(pad: str | Path) -> bytes:
    data = Path(pad).read_bytes()
    assert data.startswith(b"%PDF-1.4"), "geen geldige PDF-kop"
    assert data.rstrip().endswith(b"%%EOF"), "geen geldig PDF-einde"
    return data


class AfleverbewijsDagTest(unittest.TestCase):
    """181 — afleverbewijs per draaidag."""

    def test_bouwt_een_pdf_met_de_kaarten_van_de_draaidag(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            gegevens = {
                "datum": "2026-12-16", "productie": "Bruiloft Van Dijk",
                "klant": "Familie Van Dijk",
                "kaarten": [
                    {"kaart": "CAM-A-001", "bestanden": 120, "bytes": 2_000_000_000,
                     "sha256": "a" * 64, "status": "gecontroleerd"},
                    {"kaart": "CAM-B-002", "bestanden": 80, "bytes": 1_000_000_000,
                     "sha256": "b" * 64, "status": "gecontroleerd"},
                ],
            }
            pad = bewijsstukken.afleverbewijs_per_draaidag(
                gegevens, Path(tmp) / "bewijs" / "draaidag.pdf", ontvanger="Regie")
            pdf = geldige_pdf(pad)
            for verwacht in (b"CAM-A-001", b"CAM-B-002", b"Familie Van Dijk",
                             b"Handtekening ontvanger", b"Ondertekening"):
                self.assertIn(verwacht, pdf)

    def test_zonder_kaarten_blijft_de_pdf_geldig(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            pad = bewijsstukken.afleverbewijs_per_draaidag(
                {"datum": "2026-12-16"}, Path(tmp) / "leeg.pdf")
            geldige_pdf(pad)


class HashlijstTest(unittest.TestCase):
    """182 en 183 — de hashlijst als spreadsheet en als PDF."""

    BESTANDEN = [
        {"bestand": "clip01.mov", "size": 400_000, "sha256": "1" * 64, "status": "gecontroleerd"},
        {"bestand": "clip02.mov", "size": 250_000, "sha256": "2" * 64, "status": "gecontroleerd"},
        {"bestand": "kapot.mov", "size": 0, "sha256": "", "status": "mislukt"},
    ]

    def test_spreadsheet_heeft_bom_puntkomma_en_alle_bestanden(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            pad = bewijsstukken.hashlijst_spreadsheet(
                self.BESTANDEN, Path(tmp) / "hash.csv", kaart="CAM-A-001",
                productie="Bruiloft")
            ruw = pad.read_bytes()
            self.assertTrue(ruw.startswith(b"\xef\xbb\xbf"), "Excel wil UTF-8 met BOM")
            regels = list(csv.DictReader(pad.read_text(encoding="utf-8-sig").splitlines(),
                                         delimiter=";"))
            self.assertEqual(len(regels), 3)
            self.assertEqual({r["bestand"] for r in regels},
                             {"clip01.mov", "clip02.mov", "kapot.mov"})
            for regel in regels:
                self.assertEqual(regel["kaart"], "CAM-A-001")
                self.assertEqual(regel["productie"], "Bruiloft")

    def test_uit_hashlijst_pdf_komt_een_geldige_pdf(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            pad = bewijsstukken.hashlijst_pdf(self.BESTANDEN, Path(tmp) / "hash.pdf",
                                              kaart="CAM-A-001")
            pdf = geldige_pdf(pad)
            self.assertIn(b"clip01.mov", pdf)
            self.assertIn(b"SHA-256", pdf)
            self.assertIn(b"Aantal bestanden: 3", pdf)


class LeveringsnotaTest(unittest.TestCase):
    """184 — leveringsnota."""

    def test_bouwt_een_pdf_met_de_posten(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            gegevens = {
                "klant": "Familie Van Dijk", "productie": "Bruiloft", "datum": "2026-12-16",
                "regels": [
                    {"omschrijving": "SSD met media", "aantal": 1, "eenheid": "stuk"},
                    {"omschrijving": "Kopie in de cloud", "aantal": 2, "eenheid": "TB"},
                ],
            }
            pad = bewijsstukken.leveringsnota(gegevens, Path(tmp) / "nota.pdf",
                                              ontvanger="Regie")
            pdf = geldige_pdf(pad)
            self.assertIn(b"Familie Van Dijk", pdf)
            self.assertIn(b"SSD met media", pdf)
            self.assertIn(b"Totaal aantal posten: 2", pdf)


class RapportTest(unittest.TestCase):
    """185, 193, 194, 199, 200 — de rapporten als markdown."""

    def test_weekrapport_telt_en_heeft_ondertekening(self) -> None:
        gegevens = {
            "week": "week 51", "van": "14-12-2026", "tot": "20-12-2026",
            "opleveringen": [
                {"datum": "15-12-2026", "klant": "Van Dijk", "kaarten": 2, "bytes": 3_000_000_000},
                {"datum": "16-12-2026", "klant": "Jansen", "kaarten": 1, "bytes": 1_000_000_000},
            ],
        }
        tekst = bewijsstukken.weekrapport(gegevens)
        self.assertIn("Opleveringen: **2**", tekst)
        self.assertIn("Kaarten: **3**", tekst)
        self.assertIn("Ondertekening", tekst)
        self.assertIn("Handtekening", tekst)
        self.assertIn("Van Dijk", tekst)

    def test_weekrapport_kan_naar_een_bestand(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            pad = Path(tmp) / "week.md"
            bewijsstukken.weekrapport({"week": "week 1"}, pad)
            self.assertIn("Weekrapport", pad.read_text(encoding="utf-8"))

    def test_uitzonderingenrapport_telt_elke_regel(self) -> None:
        uitzonderingen = [
            {"kaart": "CAM-A", "bestand": "kapot.mov", "reden": "leesfout",
             "moment": "2026-12-16T09:00:00+00:00"},
            {"kaart": "CAM-B", "bestand": "clip.mov", "reden": "overgeslagen",
             "moment": "2026-12-16T09:05:00+00:00"},
        ]
        tekst = bewijsstukken.uitzonderingenrapport(uitzonderingen, periode="week 51")
        self.assertIn("Uitzonderingen: **2**", tekst)
        self.assertIn("leesfout", tekst)
        self.assertIn("Ondertekening", tekst)

    def test_uitzonderingenrapport_zonder_regels_zegt_dat(self) -> None:
        tekst = bewijsstukken.uitzonderingenrapport([])
        self.assertIn("Uitzonderingen: **0**", tekst)
        self.assertIn("geen uitzonderingen", tekst)

    def test_fotorapport_telt_en_toont_de_selectie(self) -> None:
        fotos = [
            {"bestand": "IMG_1.jpg", "camera": "A7IV", "iso": 400, "diafragma": "f/2.8",
             "sluitertijd": "1/250", "keuze": "ja"},
            {"bestand": "IMG_2.jpg", "camera": "A7IV", "iso": 800, "diafragma": "f/4",
             "sluitertijd": "1/125", "keuze": "nee"},
            {"bestand": "IMG_3.jpg", "camera": "A7IV", "iso": 100, "diafragma": "f/8",
             "sluitertijd": "1/500", "keuze": "geselecteerd"},
        ]
        tekst = bewijsstukken.fotorapport(fotos, productie="Portret")
        self.assertIn("Foto's: **3**", tekst)
        self.assertIn("Geselecteerd: **2**", tekst)
        self.assertIn("IMG_1.jpg", tekst)
        self.assertIn("Ondertekening", tekst)

    def test_onderhoudsrapport_telt_de_schijven_en_de_aandacht(self) -> None:
        gegevens = {
            "datum": "2026-12-16", "wie": "Tom",
            "schijven": [
                {"naam": "SSD-A", "uren": 1000, "temperatuur": 40, "status": "in orde"},
                {"naam": "SSD-B", "uren": 44000, "temperatuur": 70, "status": "te warm"},
            ],
        }
        tekst = bewijsstukken.onderhoudsrapport(gegevens)
        self.assertIn("Schijven: **2**", tekst)
        self.assertIn("Vragen aandacht: **1**", tekst)
        self.assertIn("SSD-B", tekst)
        self.assertIn("Ondertekening", tekst)

    def test_controlebewijs_noemt_wat_er_is_nagekeken_en_de_uitslag(self) -> None:
        gegevens = {
            "wat": "manifest van de SSD-kopie", "wanneer": "2026-12-16T10:00:00+00:00",
            "uitslag": "in orde",
            "bestanden": [
                {"bestand": "clip01.mov", "sha256": "a" * 64},
                {"bestand": "clip02.mov", "sha256": "b" * 64},
            ],
        }
        tekst = bewijsstukken.controlebewijs(gegevens)
        self.assertIn("Bestanden gecontroleerd: **2**", tekst)
        self.assertIn("Uitslag: **in orde**", tekst)
        self.assertIn("a" * 64, tekst)
        self.assertIn("Ondertekening", tekst)


class LabelTest(unittest.TestCase):
    """195 en 196 — de labels die op de schijf zelf gaan."""

    def test_schijflabel_toont_de_velden_binnen_een_kader(self) -> None:
        label = bewijsstukken.schijflabel({
            "naam": "SSD-A", "inhoud": "Bruiloft Van Dijk", "klant": "Van Dijk",
            "productie": "Bruiloft", "datum": "2026-12-16",
        })
        regels = label.splitlines()
        self.assertEqual(regels[0][0], "+")
        self.assertEqual(regels[0][-1], "+")
        self.assertEqual(regels[-1][0], "+")
        self.assertIn("SSD-A", label)
        self.assertIn("Bruiloft Van Dijk", label)

    def test_schijflabel_werkt_ook_met_alleen_een_naam(self) -> None:
        label = bewijsstukken.schijflabel("SSD-C")
        self.assertIn("SSD-C", label)
        self.assertIn("SCHIJFLABEL", label)

    def test_qr_schijflabel_geeft_een_vast_tekstblok_met_de_gegevens(self) -> None:
        gegevens = {"schijf": "SSD-A", "kaart": "CAM-A-001"}
        blok = bewijsstukken.qr_schijflabel(gegevens)
        self.assertIn("kaart=CAM-A-001", blok)
        self.assertIn("schijf=SSD-A", blok)
        self.assertIn("\u2588\u2588", blok)
        self.assertNotEqual(blok, bewijsstukken.qr_schijflabel({"schijf": "SSD-B"}))

    def test_qr_schijflabel_is_deterministisch(self) -> None:
        gegevens = {"schijf": "SSD-A"}
        self.assertEqual(bewijsstukken.qr_schijflabel(gegevens),
                         bewijsstukken.qr_schijflabel(gegevens))


class InventarislijstTest(unittest.TestCase):
    """197 — inventarislijst met bestanden, groottes en controlesommen."""

    def test_berekent_de_echte_controlesommen(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            basis = Path(tmp)
            (basis / "sub").mkdir()
            inhoud_a = b" eerste bestand "
            inhoud_b = b"tweede bestand, iets langer"
            (basis / "a.bin").write_bytes(inhoud_a)
            (basis / "sub" / "b.bin").write_bytes(inhoud_b)
            uit = bewijsstukken.inventarislijst(basis)
            self.assertEqual(uit["aantal"], 2)
            self.assertEqual(uit["bytes"], len(inhoud_a) + len(inhoud_b))
            per_pad = {b["pad"]: b for b in uit["bestanden"]}
            self.assertEqual(per_pad["a.bin"]["sha256"],
                             hashlib.sha256(inhoud_a).hexdigest())
            self.assertEqual(per_pad["sub/b.bin"]["sha256"],
                             hashlib.sha256(inhoud_b).hexdigest())

    def test_schrijft_een_spreadsheet_met_bom(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            basis = Path(tmp) / "bron"
            basis.mkdir()
            (basis / "a.bin").write_bytes(b"inhoud")
            pad = Path(tmp) / "lijst.csv"
            uit = bewijsstukken.inventarislijst(basis, pad)
            self.assertEqual(uit["spreadsheet"], str(pad))
            ruw = pad.read_bytes()
            self.assertTrue(ruw.startswith(b"\xef\xbb\xbf"))
            regels = list(csv.DictReader(pad.read_text(encoding="utf-8-sig").splitlines(),
                                         delimiter=";"))
            self.assertEqual(regels[0]["bestand"], "a.bin")
            self.assertEqual(len(regels[0]["sha256"]), 64)

    def test_weigert_een_map_die_niet_bestaat(self) -> None:
        with self.assertRaises(ValueError):
            bewijsstukken.inventarislijst("/bestaat/helemaal/niet")


class BeschrijfTest(unittest.TestCase):
    def test_beschrijf_noemt_alle_twaalf_opties(self) -> None:
        tekst = bewijsstukken.beschrijf()
        for nummer, omschrijving, functie in bewijsstukken.OPTIES:
            self.assertIn(str(nummer), tekst)
            self.assertIn(omschrijving, tekst)
            self.assertIn(functie, tekst)
        self.assertEqual(len(bewijsstukken.OPTIES), 12)


if __name__ == "__main__":
    unittest.main()
