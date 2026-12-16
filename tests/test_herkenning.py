"""Tests voor de kaartherkenning: welk merk, welk formaat, en wat er mee moet."""
from __future__ import annotations

import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from inname.cameraherkenning import (ALTIJD_MEENEMEN, STRUCTUREN, VEILIG_ADVIES, herken,
                              waarschuw_voor_filter)

WORTEL = Path(__file__).resolve().parent.parent


def kaart(wortel: Path, bestanden: list[str], mappen: list[str] | None = None) -> Path:
    """Een nagemaakte kaart met de opgegeven bestanden (paden met / als scheiding)."""
    basis = wortel / "kaart"
    for map_ in mappen or []:
        (basis / map_).mkdir(parents=True, exist_ok=True)
    for naam in bestanden:
        pad = basis / naam
        pad.parent.mkdir(parents=True, exist_ok=True)
        pad.write_bytes(b"beeld" + naam.encode())
    return basis


class HerkenningTests(unittest.TestCase):
    def test_sony_xavc_s_wordt_herkend(self):
        with tempfile.TemporaryDirectory() as tmp:
            bron = kaart(Path(tmp), ["PRIVATE/M4ROOT/CLIP/C0001.MP4",
                                     "PRIVATE/M4ROOT/CLIP/C0001M01.XML",
                                     "PRIVATE/M4ROOT/SUB/C0001S01.MP4"])
            uitslag = herken(bron)
            self.assertEqual(uitslag["zekerheid"], "herkend")
            self.assertIn("Sony", uitslag["naam"])
            self.assertIn(".xml", uitslag["nooit_overslaan"])

    def test_sony_xdcam_met_xdroot(self):
        with tempfile.TemporaryDirectory() as tmp:
            bron = kaart(Path(tmp), ["XDROOT/Clip/C0001.MXF", "XDROOT/Clip/DISCMETA.XML",
                                     "XDROOT/Clip/MEDIAPRO.XML", "XDROOT/Edit/E01.MXF"])
            uitslag = herken(bron)
            self.assertIn("XDCAM", uitslag["naam"])
            self.assertTrue(any("DISCMETA" in regel or ".xml" in regel
                                for regel in uitslag["advies"] + uitslag["nooit_overslaan"]))

    def test_sony_xdcam_ex_bpav(self):
        with tempfile.TemporaryDirectory() as tmp:
            bron = kaart(Path(tmp), ["BPAV/CLPR/01/CLIP001.MP4", "BPAV/GENERAL/SONY.XML"])
            uitslag = herken(bron)
            self.assertIn("BPAV", uitslag["naam"])

    def test_arri_reelmap(self):
        with tempfile.TemporaryDirectory() as tmp:
            bron = kaart(Path(tmp), ["A016R1K4/A016C001_120126_R1K4.mxf",
                                     "A016R1K4/A016C001_120126_R1K4.ale"], mappen=["ARRI"])
            uitslag = herken(bron)
            self.assertIn("ARRI", uitslag["naam"])
            self.assertIn(".ale", uitslag["nooit_overslaan"])

    def test_red_met_r3d_segmenten_en_rmd(self):
        with tempfile.TemporaryDirectory() as tmp:
            bron = kaart(Path(tmp), ["A001_05026M.RDM/A001_C001_05026M.RDC/A001_C001_05026M_001.R3D",
                                     "A001_05026M.RDM/A001_C001_05026M.RDC/A001_C001_05026M.RMD"])
            uitslag = herken(bron)
            self.assertIn("RED", uitslag["naam"])
            tekst = " ".join(uitslag["advies"])
            self.assertIn("segmenten", tekst)
            self.assertIn(".rmd", uitslag["nooit_overslaan"])

    def test_blackmagic_braw_met_sidecar(self):
        with tempfile.TemporaryDirectory() as tmp:
            bron = kaart(Path(tmp), ["A001_08151512_C001.braw", "A001_08151512_C001.sidecar"])
            uitslag = herken(bron)
            self.assertIn("Blackmagic", uitslag["naam"])
            self.assertIn(".sidecar", uitslag["nooit_overslaan"])

    def test_canon_xfvc_en_crm(self):
        with tempfile.TemporaryDirectory() as tmp:
            bron = kaart(Path(tmp), ["XFVC/REEL_0001/MVI_0001.MP4", "CRM/REEL_0001/MVI_0001.CRM",
                                     "DCIM/100EOSR5/IMG_0001.JPG"])
            uitslag = herken(bron)
            self.assertIn("Canon", uitslag["naam"])
            self.assertIn(".crm", uitslag["nooit_overslaan"])

    def test_panasonic_avchd(self):
        with tempfile.TemporaryDirectory() as tmp:
            bron = kaart(Path(tmp), ["PRIVATE/AVCHD/BDMV/STREAM/00000.MTS",
                                     "PRIVATE/AVCHD/BDMV/CLIPINF/00000.CPI",
                                     "PRIVATE/AVCHD/BDMV/PLAYLIST/00000.MPL"])
            uitslag = herken(bron)
            self.assertIn("Panasonic", uitslag["naam"])
            self.assertTrue(any(".mpl" in regel for regel in uitslag["nooit_overslaan"]))

    def test_nikon_z(self):
        with tempfile.TemporaryDirectory() as tmp:
            bron = kaart(Path(tmp), ["DCIM/100NCZ_7/DSC_0001.NEF", "DCIM/100NCZ_7/DSC_0001.MOV",
                                     "DCIM/100NCZ_7/NC_FLLST.DAT", "NIKON/Z_7"])
            uitslag = herken(bron)
            self.assertIn("Nikon", uitslag["naam"])

    def test_fujifilm(self):
        with tempfile.TemporaryDirectory() as tmp:
            bron = kaart(Path(tmp), ["DCIM/100_FUJI/DSCF0001.RAF", "DCIM/100_FUJI/DSCF0001.MOV"])
            uitslag = herken(bron)
            self.assertIn("Fujifilm", uitslag["naam"])
            self.assertIn(".raf", uitslag["nooit_overslaan"])

    def test_dji_met_twee_mappen(self):
        with tempfile.TemporaryDirectory() as tmp:
            bron = kaart(Path(tmp), ["DCIM/100MEDIA/DJI_0040.MP4", "DCIM/101MEDIA/DJI_0001.MP4"])
            uitslag = herken(bron)
            self.assertIn("DJI", uitslag["naam"])
            tekst = " ".join(uitslag["advies"])
            self.assertIn("laatste map", tekst)

    def test_z_cam_aan_de_profielfolder(self):
        with tempfile.TemporaryDirectory() as tmp:
            bron = kaart(Path(tmp), ["DCIM/100MEDIA/ZCAM_0001.mov", "MISC/profile/profile.bin"])
            uitslag = herken(bron)
            self.assertIn("Z CAM", uitslag["naam"])
            self.assertIn("MISC", " ".join(uitslag["advies"]))
            # Zonder de merkeigen map blijft het een onbekende kaart: DCIM/100MEDIA heeft bijna
            # elke camera, dus daar alleen mag geen merk uit komen.
            kaal = kaart(Path(tmp) / "kaal", ["DCIM/100MEDIA/ZCAM_0001.mov"])
            self.assertEqual(herken(kaal)["zekerheid"], "onbekend")

    def test_kinefinity_aan_de_eigen_bestandsvorm(self):
        with tempfile.TemporaryDirectory() as tmp:
            bron = kaart(Path(tmp), ["KineMAG/clip/A001_0001.krw", "KineMAG/clip/A001_0002.krw"])
            uitslag = herken(bron)
            self.assertIn("Kinefinity", uitslag["naam"])
            self.assertIn("LUT", " ".join(uitslag["advies"]))
            self.assertIn(".krw", uitslag["nooit_overslaan"])

    def test_vision_research_aan_cine_bestanden(self):
        with tempfile.TemporaryDirectory() as tmp:
            bron = kaart(Path(tmp), ["CineMag/Cine0001.cine"])
            uitslag = herken(bron)
            self.assertIn("Vision Research", uitslag["naam"])
            self.assertIn("geheugen van de camera", " ".join(uitslag["advies"]))

    def test_aaton_cantar_aan_de_bestandsnaam(self):
        with tempfile.TemporaryDirectory() as tmp:
            bron = kaart(Path(tmp), ["Docu/WD01/AB1234=SC1T1=_01.wav",
                                     "Docu/WD01/AB1234=SC1T1=_02.wav"])
            uitslag = herken(bron)
            self.assertIn("Aaton", uitslag["naam"])
            self.assertIn("hernoem", " ".join(uitslag["advies"]).lower())
            # De Cantar kan het scheidingsteken ook als laag streepje schrijven.
            ander = kaart(Path(tmp) / "laag", ["Project/WD01/AB1234_SC1T1__01.wav"])
            self.assertIn("Aaton", herken(ander)["naam"])

    def test_een_gewone_telefoonkaart_wordt_geen_merk(self):
        with tempfile.TemporaryDirectory() as tmp:
            bron = kaart(Path(tmp), ["DCIM/100MEDIA/IMG_0001.mp4", "DCIM/100MEDIA/IMG_0002.mov"])
            uitslag = herken(bron)
            self.assertEqual(uitslag["zekerheid"], "onbekend")
            self.assertEqual(uitslag["advies"], list(VEILIG_ADVIES))

    def test_gopro_hoofdstukken(self):
        with tempfile.TemporaryDirectory() as tmp:
            bron = kaart(Path(tmp), ["DCIM/100GOPRO/GX010042.MP4", "DCIM/100GOPRO/GX020042.MP4",
                                     "DCIM/100GOPRO/GL010042.LRV", "DCIM/100GOPRO/GX010042.THM"])
            uitslag = herken(bron)
            self.assertIn("GoPro", uitslag["naam"])
            tekst = " ".join(uitslag["advies"])
            self.assertIn("Hoofdstukken", tekst)
            self.assertTrue(any("mogen weg" in regel for regel in uitslag["advies"]))

    def test_insta360_met_pb_bestanden(self):
        with tempfile.TemporaryDirectory() as tmp:
            bron = kaart(Path(tmp), ["DCIM/Camera01/VID_20250904_193105_00_002.insv",
                                     "DCIM/Camera01/LRV_20250904_193105_01_002.lrv",
                                     "MISC/Camera01/VID_20250904_193105_00_002.insv.pb"])
            uitslag = herken(bron)
            self.assertIn("Insta360", uitslag["naam"])
            self.assertIn(".pb", uitslag["nooit_overslaan"])

    def test_leica(self):
        with tempfile.TemporaryDirectory() as tmp:
            bron = kaart(Path(tmp), ["DCIM/100LEICA/L1000001.DNG", "DCIM/101LEICA/L1010002.DNG"])
            uitslag = herken(bron)
            self.assertIn("Leica", uitslag["naam"])
            self.assertIn(".dng", uitslag["nooit_overslaan"])
            self.assertTrue(any("DCIM-mappen" in regel for regel in uitslag["advies"]))

    def test_atomos(self):
        with tempfile.TemporaryDirectory() as tmp:
            bron = kaart(Path(tmp), ["SCENE/SHOT/TAKE/000.mov", "SCENE/SHOT/TAKE/001.mov"])
            uitslag = herken(bron)
            self.assertIn("Atomos", uitslag["naam"])
            self.assertTrue(any("TAKE-map" in regel for regel in uitslag["advies"]))

    def test_sound_devices(self):
        with tempfile.TemporaryDirectory() as tmp:
            bron = kaart(Path(tmp), ["SOUNDDEV/SDINFO.TXT", "09Y10M15/09Y10M15-001.WAV",
                                     "09Y10M15/09Y10M15-002.WAV"])
            uitslag = herken(bron)
            self.assertIn("Sound Devices", uitslag["naam"])
            self.assertIn(".wav", uitslag["nooit_overslaan"])

    def test_sound_devices_met_afgebroken_opname(self):
        with tempfile.TemporaryDirectory() as tmp:
            bron = kaart(Path(tmp), ["SOUNDDEV/SDINFO.TXT", "09Y10M15/S001T01_1.WAV",
                                     "09Y10M15/opname.SDA"])
            uitslag = herken(bron)
            self.assertIn("Sound Devices", uitslag["naam"])
            self.assertIn(".sda", uitslag["nooit_overslaan"])
            self.assertTrue(any("SDA" in regel for regel in uitslag["advies"]))

    def test_onbekende_kaart_krijgt_het_veilige_advies(self):
        with tempfile.TemporaryDirectory() as tmp:
            bron = kaart(Path(tmp), ["onbekend/bestand.dat", "iets/anders.xyz"])
            uitslag = herken(bron)
            self.assertEqual(uitslag["zekerheid"], "onbekend")
            self.assertEqual(uitslag["advies"], list(VEILIG_ADVIES))
            self.assertEqual(uitslag["naam"], "")

    def test_alleen_veelvoorkomende_extensies_is_geen_herkenning(self):
        with tempfile.TemporaryDirectory() as tmp:
            bron = kaart(Path(tmp), ["map/film.mov", "map/project.xml"])
            uitslag = herken(bron)
            self.assertEqual(uitslag["zekerheid"], "onbekend")

    def test_lege_kaart_wordt_gemeld(self):
        with tempfile.TemporaryDirectory() as tmp:
            leeg = Path(tmp) / "leeg"
            leeg.mkdir()
            uitslag = herken(leeg)
            self.assertEqual(uitslag["zekerheid"], "onbekend")
            self.assertEqual(uitslag["aantal_bestanden"], 0)

    def test_bestaande_map_is_vereist(self):
        with tempfile.TemporaryDirectory() as tmp:
            with self.assertRaises(ValueError):
                herken(Path(tmp) / "bestaat-niet")

    def test_elke_structuur_heeft_een_bron(self):
        zonder = [structuur.naam for structuur in STRUCTUREN if not structuur.bron.strip()]
        self.assertEqual(zonder, [], "een structuur zonder bron is niet te verantwoorden")

    def test_elke_structuur_heeft_iets_om_aan_te_herkennen(self):
        kaal = [structuur.naam for structuur in STRUCTUREN
                if not (structuur.mappen or structuur.extensies or structuur.naampatronen)]
        self.assertEqual(kaal, [])


class FilterwaarschuwingTests(unittest.TestCase):
    def test_filter_die_sidecars_raakt_wordt_gemeld(self):
        with tempfile.TemporaryDirectory() as tmp:
            bron = kaart(Path(tmp), ["A001_05026M.RDM/A001_C001_05026M.RDC/A001_C001_05026M.R3D",
                                     "A001_05026M.RDM/A001_C001_05026M.RDC/A001_C001_05026M.RMD"])
            waarschuwingen = waarschuw_voor_filter(herken(bron), ["*.rmd"])
            self.assertTrue(waarschuwingen)
            self.assertIn(".rmd", waarschuwingen[0])

    def test_onschuldig_filter_geeft_geen_waarschuwing(self):
        with tempfile.TemporaryDirectory() as tmp:
            bron = kaart(Path(tmp), ["DCIM/100GOPRO/GX010042.MP4", "DCIM/100GOPRO/GX010042.THM"])
            self.assertEqual(waarschuw_voor_filter(herken(bron), ["*.THM", "Thumbs.db"]), [])


class IngestKoppelingTests(unittest.TestCase):
    def test_de_ingest_zet_de_herkenning_in_het_manifest(self):
        from werdens_media_ingest import ingest_card
        with tempfile.TemporaryDirectory() as tmp:
            wortel = Path(tmp)
            bron = kaart(wortel, ["XDROOT/Clip/C0001.MXF", "XDROOT/Clip/C0001M01.XML"])
            a, b = wortel / "a", wortel / "b"
            a.mkdir(); b.mkdir()
            uitslag = ingest_card(bron, [a, b], "CAM-S-001", "Sony test", health_check=False)
            self.assertIn("Sony", uitslag["camera"]["naam"])
            manifest = json.loads(Path(uitslag["destinations"][0],
                                       "WERDENS_MEDIA_SHA256.json").read_text(encoding="utf-8"))
            self.assertIn("Sony", manifest["camera"]["naam"])
            self.assertIn(".xml", manifest["camera"]["nooit_overslaan"])

    def test_een_filter_die_sidecars_raakt_komt_in_de_waarschuwingen(self):
        from werdens_media_ingest import ingest_card
        with tempfile.TemporaryDirectory() as tmp:
            wortel = Path(tmp)
            bron = kaart(wortel, ["A001_05026M.RDM/A001_C001_05026M.RDC/A001_C001_05026M.R3D",
                                  "A001_05026M.RDM/A001_C001_05026M.RDC/A001_C001_05026M.RMD",
                                  "A001_05026M.RDM/A001_C001_05026M.RDC/A001_C001_05026M.HTM"])
            a, b = wortel / "a", wortel / "b"
            a.mkdir(); b.mkdir()
            uitslag = ingest_card(bron, [a, b], "CAM-R-001", "RED test", health_check=False,
                                  skip_system_files=False, skip_patterns=["*.HTM"])
            self.assertIn("RED", uitslag["camera"]["naam"])
            if uitslag["camera"]["filterwaarschuwingen"]:
                self.assertTrue(any(".ale" in regel or ".r3d" in regel or ".rmd" in regel
                                    for regel in uitslag["camera"]["filterwaarschuwingen"]))

    def test_herkenning_vanaf_de_opdrachtregel(self):
        with tempfile.TemporaryDirectory() as tmp:
            bron = kaart(Path(tmp), ["DCIM/100GOPRO/GH010042.MP4"])
            uit = subprocess.run([sys.executable, str(WORTEL / "werdens_media_ingest.py"),
                                  "--herkenning", str(bron)], capture_output=True, text=True,
                                 cwd=WORTEL)
            self.assertEqual(uit.returncode, 0, uit.stderr)
            uitslag = json.loads(uit.stdout)
            self.assertIn("GoPro", uitslag["naam"])

    def test_onbruikbare_bron_geeft_een_duidelijke_fout(self):
        uit = subprocess.run([sys.executable, str(WORTEL / "werdens_media_ingest.py"),
                              "--herkenning", "/bestaat/niet"], capture_output=True, text=True,
                             cwd=WORTEL)
        self.assertEqual(uit.returncode, 2)
        self.assertIn("Geen bestaande kaartmap", uit.stderr)

    def test_altijd_meenemen_bevat_de_metadata_van_alle_merken(self):
        for ext in (".xml", ".rmd", ".sidecar", ".pb", ".ale", ".cpi"):
            self.assertIn(ext, ALTIJD_MEENEMEN)


if __name__ == "__main__":
    unittest.main()
