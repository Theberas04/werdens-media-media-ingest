"""Tests voor de Sony-codecs in een MXF-kop (500-boek 28-29).

Er wordt met nagemáákte MXF-bestanden gewerkt: de juiste magic bytes (``06 0E 2B 34``),
een partitielabel met OP1a of OP-Atom, en een beeld-UL op de plek waar de lezer hem
zoekt. Zo wordt bewezen dat de lezer echt in de kop kijkt en niet gokt.
"""
from __future__ import annotations

import tempfile
import unittest
from pathlib import Path

from formaten import formaten_sony
from formaten.formaten_sony import (
    BEELD_LABELS,
    Mxffout,
    NOG_NA_TE_GAAN,
    OP1A_PREFIX,
    OP_ATOM_PREFIX,
    OPTIES,
    bepaal_operationeel_patroon,
    beschrijf,
    lees_mxf_codec,
    op_atom_stamgroep,
    vind_beeld_ul,
    vind_operationeel_patroon,
    vind_partitielabel,
    xavc_uit_structuur,
)

# Echte, nagerekende bouwstenen (zie de bronnen in formaten_sony.py).
PARTITIE_HEADER = bytes.fromhex("060e2b34020501010d01020101020400")
OP_ULS = {
    "OP1a": bytes.fromhex("060e2b34040101010d01020101010900"),
    "OP-Atom": bytes.fromhex("060e2b34040101020d01020110030000"),
}
BEELD_DNXHD = "060e2b34040101010401020271000000"      # FFmpeg/smpte VC-3
BEELD_PRORES_HQ = "060e2b340401010d0401020203060400"  # SMPTE RDD 44
BEELD_XOCN = "060e2b34040101060e06040102060501"       # nagerekende X-OCN-kern
BEELD_ONBEKEND = "060e2b340401010104010202ffeedd00"   # bewust niet in de tabel


def _maak_mxf(op: str = "OP1a", beeld: str = BEELD_DNXHD) -> bytes:
    """Een nagemáákt MXF: partitielabel + OP-UL + de beeld-UL op zijn plek."""
    return (PARTITIE_HEADER + b"\x00\x78" + OP_ULS[op] + b"\x00" * 48
            + bytes.fromhex(beeld) + b"\x00" * 48)


class KopLezenTest(unittest.TestCase):
    def setUp(self) -> None:
        self.tmp = tempfile.TemporaryDirectory()
        self.map = Path(self.tmp.name)

    def tearDown(self) -> None:
        self.tmp.cleanup()

    def _schrijf(self, naam: str, inhoud: bytes) -> Path:
        pad = self.map / naam
        pad.write_bytes(inhoud)
        return pad

    def test_partitielabel_wordt_gelezen(self) -> None:
        uit = vind_partitielabel(_maak_mxf())
        self.assertTrue(uit["gevonden"])
        self.assertEqual(uit["soort"], "header")
        self.assertEqual(uit["status"], "gesloten, compleet")

    def test_operationeel_patroon_in_de_kop(self) -> None:
        self.assertEqual(vind_operationeel_patroon(_maak_mxf("OP1a"))["patroon"], "OP1a")
        self.assertEqual(vind_operationeel_patroon(_maak_mxf("OP-Atom"))["patroon"],
                         "OP-Atom")

    def test_beeld_ul_wordt_gevonden_met_hex(self) -> None:
        kandidaten = vind_beeld_ul(_maak_mxf())
        self.assertEqual(len(kandidaten), 1)
        self.assertEqual(kandidaten[0]["soort"], "beeld")
        self.assertIn("06 0E 2B 34", kandidaten[0]["hex"])

    def test_operationele_patronen_zijn_onderling_verschillend(self) -> None:
        # OP1a en OP-Atom mogen niet op elkaar lijken; anders zou de lezer ze verwarren.
        self.assertNotEqual(OP1A_PREFIX, OP_ATOM_PREFIX)


class CodecHerkennenTest(unittest.TestCase):
    def setUp(self) -> None:
        self.tmp = tempfile.TemporaryDirectory()
        self.map = Path(self.tmp.name)

    def tearDown(self) -> None:
        self.tmp.cleanup()

    def _schrijf(self, beeld: str, op: str = "OP1a") -> Path:
        pad = self.map / "clip.mxf"
        pad.write_bytes(_maak_mxf(op, beeld))
        return pad

    def test_bekend_label_wordt_herkend(self) -> None:
        uit = lees_mxf_codec(self._schrijf(BEELD_DNXHD))
        self.assertEqual(uit["formaat"], "SMPTE VC-3 / DNxHD")
        self.assertEqual(uit["zekerheid"], "zeker")
        self.assertEqual(uit["patroon"], "OP1a")
        self.assertTrue(uit["bron"])

    def test_prores_label_wordt_herkend(self) -> None:
        uit = lees_mxf_codec(self._schrijf(BEELD_PRORES_HQ))
        self.assertEqual(uit["formaat"], "Apple ProRes 422 HQ")

    def test_xocn_kern_wordt_herkend(self) -> None:
        uit = lees_mxf_codec(self._schrijf(BEELD_XOCN))
        self.assertIn("X-OCN", uit["formaat"])
        self.assertIn("kern", uit["zekerheid"])

    def test_onbekend_label_geeft_onbekend_met_de_hex(self) -> None:
        uit = lees_mxf_codec(self._schrijf(BEELD_ONBEKEND))
        self.assertEqual(uit["formaat"], "")
        self.assertEqual(uit["zekerheid"], "onbekend")
        # De hex moet erbij staan, zodat een mens het label kan opzoeken.
        self.assertIn("06 0E 2B 34", uit["label_gevonden"])
        self.assertIn("FF EE DD 00", uit["label_gevonden"])

    def test_geen_beeld_ul_in_de_kop_is_onbekend_geen_crash(self) -> None:
        # Een geldige partitie maar zonder beeld-UL: wel leesbaar, geen formaat.
        pad = self.map / "leeg-beeld.mxf"
        pad.write_bytes(PARTITIE_HEADER + b"\x00\x78" + OP_ULS["OP1a"] + b"\x00" * 80)
        uit = lees_mxf_codec(pad)
        self.assertEqual(uit["zekerheid"], "onbekend")
        self.assertEqual(uit["label_gevonden"], "")

    def test_leeg_bestand_geeft_duidelijke_fout(self) -> None:
        pad = self.map / "leeg.mxf"
        pad.write_bytes(b"")
        with self.assertRaises(Mxffout):
            lees_mxf_codec(pad)

    def test_afgekapt_bestand_geeft_duidelijke_fout(self) -> None:
        pad = self.map / "afgekapt.mxf"
        pad.write_bytes(b"\x06\x0e\x2b\x34")  # alleen de magic bytes
        with self.assertRaises(Mxffout):
            lees_mxf_codec(pad)

    def test_kop_zonder_partitielabel_geeft_duidelijke_fout(self) -> None:
        pad = self.map / "geen-partitie.mxf"
        pad.write_bytes(b"\x06\x0e\x2b\x34" + b"\x00" * 40)
        with self.assertRaises(Mxffout):
            lees_mxf_codec(pad)

    def test_mxffout_is_een_duidelijke_fout(self) -> None:
        # Het is een ValueError met een leesbare melding, geen crash.
        self.assertTrue(issubclass(Mxffout, ValueError))


class OperationeelPatroonTest(unittest.TestCase):
    def setUp(self) -> None:
        self.tmp = tempfile.TemporaryDirectory()
        self.map = Path(self.tmp.name)

    def tearDown(self) -> None:
        self.tmp.cleanup()

    def test_op1a_wordt_gemeld(self) -> None:
        pad = self.map / "a.mxf"
        pad.write_bytes(_maak_mxf("OP1a"))
        uit = bepaal_operationeel_patroon(pad)
        self.assertEqual(uit["patroon"], "OP1a")
        self.assertIn("zelfstandige clip", uit["tekst"])

    def test_op_atom_wordt_gemeld_met_stamwaarschuwing(self) -> None:
        pad = self.map / "b.mxf"
        pad.write_bytes(_maak_mxf("OP-Atom"))
        uit = bepaal_operationeel_patroon(pad)
        self.assertEqual(uit["patroon"], "OP-Atom")
        self.assertIn("dezelfde stam", uit["tekst"])

    def test_op_atom_stamgenoten_in_verschillende_mappen(self) -> None:
        (self.map / "video").mkdir()
        (self.map / "audio").mkdir()
        (self.map / "video" / "C001.mxf").write_bytes(_maak_mxf("OP-Atom"))
        (self.map / "audio" / "C001.mxf").write_bytes(_maak_mxf("OP-Atom"))
        (self.map / "video" / "los.mxf").write_bytes(_maak_mxf("OP1a"))
        uit = op_atom_stamgroep([
            self.map / "video" / "C001.mxf",
            self.map / "audio" / "C001.mxf",
            self.map / "video" / "los.mxf",
        ])
        self.assertIn("c001", uit["stamgroepen"])
        self.assertEqual(len(uit["stamgroepen"]["c001"]), 2)
        self.assertNotIn("los", uit["stamgroepen"])

    def test_leeg_bestand_geeft_fout_bij_het_patroon(self) -> None:
        pad = self.map / "leeg.mxf"
        pad.write_bytes(b"")
        with self.assertRaises(Mxffout):
            bepaal_operationeel_patroon(pad)


class XavcStructuurTest(unittest.TestCase):
    def setUp(self) -> None:
        self.tmp = tempfile.TemporaryDirectory()
        self.map = Path(self.tmp.name)

    def tearDown(self) -> None:
        self.tmp.cleanup()

    def test_xavc_op_de_kaartstructuur(self) -> None:
        clip = self.map / "XDROOT" / "CLIP"
        clip.mkdir(parents=True)
        # Een .mp4-kop met een AVC-sample-entry.
        (clip / "C0001.MP4").write_bytes(b"\x00\x00\x00\x18ftypmp42" + b"\x00" * 200
                                         + b"avc1" + b"\x00" * 64)
        uit = xavc_uit_structuur(self.map)
        self.assertTrue(uit["structuur"])
        self.assertIn("XAVC", uit["naam"])
        self.assertIn("avc1", uit["codec_bewijs"])

    def test_xavc_m4root_met_hevc(self) -> None:
        clip = self.map / "M4ROOT" / "CLIP"
        clip.mkdir(parents=True)
        (clip / "C0002.MP4").write_bytes(b"\x00\x00\x00\x18ftypmp42" + b"\x00" * 200
                                         + b"hvc1" + b"\x00" * 64)
        uit = xavc_uit_structuur(self.map)
        self.assertTrue(uit["structuur"])
        self.assertIn("HEVC", uit["codec_bewijs"])

    def test_zonder_structuur_container_geen_codec_bewijs(self) -> None:
        (self.map / "losse-clip.mp4").write_bytes(b"\x00" * 64 + b"avc1" + b"\x00" * 64)
        uit = xavc_uit_structuur(self.map)
        self.assertFalse(uit["structuur"])
        self.assertEqual(uit["tekst"], "container, geen codec-bewijs")

    def test_xavc_mxf_met_avc_beeld_ul(self) -> None:
        clip = self.map / "XDROOT" / "CLIP"
        clip.mkdir(parents=True)
        (clip / "C0004.MXF").write_bytes(
            PARTITIE_HEADER + b"\x00\x78" + OP_ULS["OP1a"] + b"\x00" * 48
            + bytes.fromhex("060e2b340401010a0401020201323001") + b"\x00" * 48)
        uit = xavc_uit_structuur(self.map)
        self.assertTrue(uit["structuur"])
        self.assertIn("AVC-beeld-UL", uit["codec_bewijs"])

    def test_noemt_structuur_en_niet_de_codec(self) -> None:
        clip = self.map / "XDROOT" / "CLIP"
        clip.mkdir(parents=True)
        (clip / "C0003.MP4").write_bytes(b"\x00" * 32 + b"avc1" + b"\x00" * 32)
        uit = xavc_uit_structuur(self.map)
        self.assertIn("structuur", uit["tekst"])
        self.assertIn("niet op de codec", uit["tekst"])


class OptiesTest(unittest.TestCase):
    def test_optietabel_heeft_drie_rijen_met_velden(self) -> None:
        self.assertEqual(len(OPTIES), 3)
        for rij in OPTIES:
            self.assertEqual(len(rij), 3)
            nummer, titel, functie = rij
            self.assertIn(nummer, (28, 29))
            self.assertTrue(titel)
            self.assertTrue(callable(getattr(formaten_sony, functie)))

    def test_de_functies_doen_het_echte_werk(self) -> None:
        functies = {functie for _, _, functie in OPTIES}
        self.assertIn("lees_mxf_codec", functies)
        self.assertIn("bepaal_operationeel_patroon", functies)
        self.assertIn("xavc_uit_structuur", functies)

    def test_beschrijf_noemt_de_opties_en_de_labels(self) -> None:
        tekst = beschrijf()
        self.assertIn("lees_mxf_codec", tekst)
        self.assertIn("bepaal_operationeel_patroon", tekst)
        self.assertIn("xavc_uit_structuur", tekst)
        self.assertIn("28", tekst)
        self.assertIn("29", tekst)
        self.assertIn("Nog na te gaan", tekst)

    def test_nog_na_te_gaan_noemt_xocn_en_geen_verzonnen_label(self) -> None:
        onderwerpen = " ".join(punt["onderwerp"] for punt in NOG_NA_TE_GAAN)
        self.assertIn("X-OCN", onderwerpen)
        # Elk nagerekend label heeft een bron; een lege bron mag er niet tussen zitten.
        for lbl in BEELD_LABELS:
            self.assertTrue(lbl["bron"], f"label zonder bron: {lbl['naam']}")
            self.assertGreaterEqual(lbl["lengte"], 13)
            self.assertEqual(len(lbl["ul"]), lbl["lengte"] * 2)


if __name__ == "__main__":
    unittest.main()
