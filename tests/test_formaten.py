"""Formaten op een kaart: herkennen aan de kop, de fourcc en de mapstructuur."""

import tempfile
import unittest
from pathlib import Path

from formaten.formaten import (
    CONTAINERS,
    FORMATEN,
    formaat_tabel,
    formaten_op_kaart,
    herken_bestand,
)


def _mov(fourcc: bytes) -> bytes:
    """Een levensechte .mov-kop: ftyp vooraan, de fourcc van het beeldspoor verderop."""
    return b"\x00\x00\x00\x14ftypqt  " + b"\x00" * 300 + b"icpf" + fourcc + b"\x00" * 64


class FormaatHerkenningsTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.kaart = Path(self.tmp.name)

    def tearDown(self):
        self.tmp.cleanup()

    def _schrijf(self, naam: str, inhoud: bytes) -> Path:
        pad = self.kaart / naam
        pad.parent.mkdir(parents=True, exist_ok=True)
        pad.write_bytes(inhoud)
        return pad

    def test_prores_familie_uit_de_fourcc(self):
        gevallen = {
            "apch": "ProRes 422",
            "apcn": "ProRes 422",
            "apcs": "ProRes 422",
            "apco": "ProRes 422",
            "ap4h": "ProRes 4444",
            "ap4x": "ProRes 4444",
            "aprn": "ProRes RAW",
            "aprh": "ProRes RAW",
        }
        for fourcc, verwacht in gevallen.items():
            with self.subTest(fourcc=fourcc):
                pad = self._schrijf(f"{fourcc}.mov", _mov(fourcc.encode()))
                uitkomst = herken_bestand(pad)
                self.assertEqual(uitkomst["zekerheid"], "zeker")
                self.assertIn(verwacht, uitkomst["formaat"])
                self.assertIn(fourcc, " ".join(uitkomst["bewijs"]))
                self.assertTrue(uitkomst["advies"])

    def test_h264_h265_av1_en_dnxhr_uit_de_fourcc(self):
        for fourcc, verwacht in (("avc1", "H.264"), ("avc3", "H.264"),
                                 ("hvc1", "H.265"), ("hev1", "H.265"),
                                 ("av01", "AV1"), ("AVdn", "DNxHR")):
            with self.subTest(fourcc=fourcc):
                pad = self._schrijf(f"clip_{fourcc}.mov", _mov(fourcc.encode()))
                self.assertIn(verwacht, herken_bestand(pad)["formaat"])

    def test_container_zonder_fourcc_wordt_eerlijk_gemeld(self):
        pad = self._schrijf("vaag.mov", b"\x00\x00\x00\x14ftypqt  " + b"\x99" * 900)
        uitkomst = herken_bestand(pad)
        self.assertEqual(uitkomst["zekerheid"], "container")
        self.assertIn("QuickTime", uitkomst["formaat"])
        self.assertIn("geen herkenbare fourcc", " ".join(uitkomst["bewijs"]))

    def test_eigen_uitvoerformaten_aan_de_extensie(self):
        for naam, verwacht in (("A001C001_260115_R1K4-0001.ari", "ARRIRAW"),
                               ("A001_260115_01.arx", "ARRIRAW"),
                               ("A001_C002_0115AB.r3d", "REDCODE"),
                               ("A001_260115.braw", "Blackmagic RAW")):
            with self.subTest(naam=naam):
                pad = self._schrijf(naam, b"\x00" * 128)
                uitkomst = herken_bestand(pad)
                self.assertEqual(uitkomst["zekerheid"], "zeker")
                self.assertIn(verwacht, uitkomst["formaat"])
                self.assertEqual(uitkomst["bewijs"][0], f"extensie {Path(naam).suffix.lower()}")

    def test_mxf_op1a_en_op_atom_uit_de_kop_en_de_namen(self):
        magie = bytes.fromhex("0d0d0dfa060e2b34") + b"\x00" * 200
        self._schrijf("A001_C001.mxf", magie)
        uitkomst = herken_bestand(self.kaart / "A001_C001.mxf")
        self.assertEqual(uitkomst["formaat"], "MXF OP1a")
        # Twee bestanden met dezelfde naam in verschillende mappen (beeld en geluid)
        # zijn samen één opname: dat is OP-Atom.
        self._schrijf("video/A001_C002.mxf", magie)
        self._schrijf("audio/A001_C002.mxf", magie)
        stammen = {}
        for pad in self.kaart.rglob("*.mxf"):
            stammen[pad.stem.casefold()] = stammen.get(pad.stem.casefold(), 0) + 1
        self.assertEqual(stammen["a001_c002"], 2)
        uitkomst = herken_bestand(self.kaart / "video" / "A001_C002.mxf", op_atom=True)
        self.assertIn("OP-Atom", uitkomst["formaat"])
        self.assertIn("nooit", " ".join(uitkomst["advies"]).lower())

    def test_bwf_wordt_van_wav_onderscheiden(self):
        self._schrijf("opname.wav", b"RIFF" + (88).to_bytes(4, "little") + b"WAVE" + b"\x00" * 40)
        self._schrijf("met_tijdcode.wav",
                      b"RIFF" + (88).to_bytes(4, "little") + b"WAVE" + b"bext" + b"\x00" * 40)
        gewoon = herken_bestand(self.kaart / "opname.wav")
        self.assertNotIn("bext", " ".join(gewoon["bewijs"]))
        self.assertIn("bext-blok", " ".join(herken_bestand(self.kaart / "met_tijdcode.wav")["bewijs"]))

    def test_beeldreeksen_en_audio(self):
        self._schrijf("scan_0001.dpx", b"SDPX" + b"\x00" * 40)
        self._schrijf("scan_0002.dpx", b"SDPX" + b"\x00" * 40)
        self._schrijf("render_0001.exr", bytes.fromhex("762f3101") + b"\x00" * 40)
        self._schrijf("foto_0001.jpg", b"\xff\xd8\xff\xe0" + b"\x00" * 40)
        self._schrijf("foto_0002.tif", b"II*\x00" + b"\x00" * 40)
        self._schrijf("muziek.aif", b"FORM" + (88).to_bytes(4, "big") + b"AIFF" + b"\x00" * 20)
        gevonden = {treffer["formaat"]: treffer for treffer in formaten_op_kaart(self.kaart)}
        dpx = next(t for naam, t in gevonden.items() if "DPX" in naam)
        self.assertEqual(dpx["aantal"], 3)
        self.assertTrue(any("reeks" in regel or "nummering" in regel for regel in dpx["advies"]))
        self.assertTrue(any("TIFF" in naam for naam in gevonden))
        self.assertTrue(any("AIFF" in naam for naam in gevonden))

    def test_mappenstructuur_geeft_xavc_en_avchd_aan(self):
        self._schrijf("AVCHD/BDMV/STREAM/00001.MTS", b"\x00" * 64)
        self._schrijf("AVCHD/BDMV/STREAM/00002.MTS", b"\x00" * 64)
        self._schrijf("XDROOT/CLIP/C0001.MXF", bytes.fromhex("0d0d0dfa060e2b34") + b"\x00" * 64)
        gevonden = {treffer["formaat"]: treffer for treffer in formaten_op_kaart(self.kaart)}
        avchd = next(t for naam, t in gevonden.items() if "AVCHD" in naam)
        # De .mts-bestanden bewijzen het formaat zelf; de map komt er niet dubbel bij.
        self.assertEqual(avchd["aantal"], 2)
        self.assertEqual(avchd["zekerheid"], "zeker")
        self.assertIn("BDMV", " ".join(avchd["advies"]))
        # XAVC is niet uit het bestand te halen (het is gewone H.264 in een MXF), maar
        # wel uit de map: die treffer blijft staan als mapstructuur.
        xavc = next(t for naam, t in gevonden.items() if "XAVC" in naam)
        self.assertEqual(xavc["zekerheid"], "mapstructuur")
        self.assertIn("xdroot", " ".join(xavc["bewijs"]))
        self.assertTrue(any("XML" in regel for regel in xavc["advies"]))

    def test_onbekend_bestand_blijft_onbekend(self):
        self._schrijf("raar.xyz", b"\x01\x02\x03")
        uitkomst = herken_bestand(self.kaart / "raar.xyz")
        self.assertEqual(uitkomst["zekerheid"], "onbekend")
        self.assertEqual(uitkomst["formaat"], "")
        self.assertIn("niet vast te stellen", " ".join(uitkomst["advies"]))
        tabel = "\n".join(formaat_tabel(formaten_op_kaart(self.kaart)))
        self.assertIn("onbekend", tabel)
        self.assertIn("extensie .xyz", tabel)

    def test_lege_kaart_geeft_geen_valse_treffer(self):
        self._schrijf("LEESMIJ.TXT", b"niets te zien")
        formaten = formaten_op_kaart(self.kaart)
        self.assertTrue(all(t["formaat"] == "" for t in formaten))
        self.assertEqual(len(formaten), 1)
        self.assertEqual(formaten[0]["zekerheid"], "onbekend")
        self.assertIn("formaat is niet vast te stellen", " ".join(formaten[0]["advies"]))

    def test_elk_formaat_heeft_een_bron_en_een_nummer(self):
        nummers = [formaat.optie for formaat in FORMATEN]
        self.assertEqual(nummers, list(range(21, 41)))
        for formaat in FORMATEN:
            with self.subTest(formaat=formaat.naam):
                self.assertTrue(formaat.bron.startswith("http"), formaat.naam)
                self.assertTrue(formaat.advies, formaat.naam)
                self.assertTrue(formaat.bijzonderheid, formaat.naam)
                self.assertTrue(formaat.extensies or formaat.magic or formaat.fourcc
                                or formaat.mappen, formaat.naam)

    def test_herkenning_neemt_de_formaten_mee(self):
        from inname.cameraherkenning import herken

        self._schrijf("Sony/FX6/C0001.mp4", _mov(b"hvc1"))
        self._schrijf("Sony/FX6/C0001M01.XML", b"<NonRealTimeMeta/>")
        uitkomst = herken(self.kaart / "Sony")
        self.assertIn("formaten", uitkomst)
        namen = [treffer["formaat"] for treffer in uitkomst["formaten"]]
        self.assertTrue(any("H.265" in naam for naam in namen))

    def test_alle_containers_zijn_bekend(self):
        """Elke container die de module kent, hoort ook een eigen regel te hebben."""
        for ext in CONTAINERS:
            with self.subTest(ext=ext):
                self.assertTrue(any(ext in formaat.extensies or ext in formaat.mappen
                                    for formaat in FORMATEN), ext)


if __name__ == "__main__":
    unittest.main()
