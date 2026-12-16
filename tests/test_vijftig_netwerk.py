"""Tests voor groep C van het 50-boek (opties 18-24): netwerk en cloud."""
from __future__ import annotations

import csv
import tempfile
import unittest
from datetime import datetime
from pathlib import Path

from doorgifte import cloud_synchronisatie
from werkspoor import vijftig_netwerk
from werkspoor.vijftig_netwerk import UploadbewijsPerBestand


class ClouddoelenTest(unittest.TestCase):
    def test_extra_clouddoelen_bevat_sharepoint_en_s3(self) -> None:
        namen = [regel["naam"] for regel in vijftig_netwerk.extra_clouddoelen()]
        self.assertIn("SharePoint", namen)
        self.assertIn("Amazon S3", namen)

    def test_extra_clouddoelen_laat_onedrive_weg(self) -> None:
        namen = [regel["naam"] for regel in vijftig_netwerk.extra_clouddoelen()]
        self.assertNotIn("Microsoft OneDrive", namen)

    def test_extra_clouddoelen_noemt_het_koppelvlak(self) -> None:
        per_naam = {regel["naam"]: regel for regel in vijftig_netwerk.extra_clouddoelen()}
        self.assertEqual(per_naam["SharePoint"]["koppelvlak"], "map")
        self.assertEqual(per_naam["Amazon S3"]["koppelvlak"], "s3")
        self.assertEqual(per_naam["NAS via SMB"]["transport_label"], "netwerkshare")

    def test_clouddoel_zoekt_er_een_op(self) -> None:
        uit = vijftig_netwerk.clouddoel("MinIO")
        self.assertEqual(uit["naam"], "MinIO")
        self.assertEqual(uit["koppelvlak"], "s3")
        self.assertTrue(uit["advies"])

    def test_maak_s3_doel_bouwt_zonder_te_versturen(self) -> None:
        uit = vijftig_netwerk.maak_s3_doel("Wasabi", "werdens", "sleutel-id", "geheim")
        self.assertEqual(uit["emmer"], "werdens")
        self.assertEqual(uit["koppelvlak"], "s3")
        self.assertIn("wasabisys", uit["eindpunt"])


class UploadvensterTest(unittest.TestCase):
    def test_snachts_valt_binnen_het_venster(self) -> None:
        uit = vijftig_netwerk.uploadvenster(datetime(2026, 12, 14, 23, 0))
        self.assertTrue(uit["binnen_venster"])
        self.assertIsNone(uit["volgend_moment"])

    def test_overdag_valt_buiten_het_venster(self) -> None:
        uit = vijftig_netwerk.uploadvenster(datetime(2026, 12, 14, 14, 0))
        self.assertFalse(uit["binnen_venster"])
        self.assertIsNotNone(uit["volgend_moment"])
        self.assertEqual(uit["volgend_moment"], "2026-12-14T19:00")

    def test_een_eigen_venster(self) -> None:
        binnen = vijftig_netwerk.uploadvenster(datetime(2026, 12, 14, 2, 0),
                                               van="01:00", tot="05:00")
        self.assertTrue(binnen["binnen_venster"])
        buiten = vijftig_netwerk.uploadvenster(datetime(2026, 12, 14, 9, 0),
                                               van="01:00", tot="05:00")
        self.assertFalse(buiten["binnen_venster"])

    def test_plan_splitst_de_wachtrij(self) -> None:
        taken = [{"card_id": "A"}, {"card_id": "B"}]
        nachts = vijftig_netwerk.plan_uploadvenster(taken, datetime(2026, 12, 14, 23, 0))
        self.assertEqual(len(nachts["nu"]), 2)
        self.assertEqual(nachts["wacht"], [])
        overdag = vijftig_netwerk.plan_uploadvenster(taken, datetime(2026, 12, 14, 12, 0))
        self.assertEqual(overdag["nu"], [])
        self.assertEqual(len(overdag["wacht"]), 2)


class VersleuteldeUploadTest(unittest.TestCase):
    def setUp(self) -> None:
        self.map = Path(tempfile.mkdtemp())
        self.bron = self.map / "bron"
        self.bron.mkdir()
        (self.bron / "clip01.mxf").write_bytes(b"beeld" * 1000)
        (self.bron / "sub").mkdir()
        (self.bron / "sub" / "clip02.wav").write_bytes(b"geluid" * 500)
        self.doel = self.map / "versleuteld"

    def test_versleutelde_upload_schrijft_enc_en_manifest(self) -> None:
        uit = vijftig_netwerk.versleutelde_upload(self.bron, self.doel, "productie-2026")
        self.assertEqual(uit["aantal"], 2)
        self.assertTrue((self.doel / "clip01.mxf.enc").is_file())
        self.assertTrue((self.doel / "sub" / "clip02.wav.enc").is_file())
        self.assertTrue((self.doel / "versleuteling.json").is_file())
        self.assertEqual(uit["sleutelafdruk"],
                         cloud_synchronisatie.sleutelafdruk("productie-2026"))

    def test_de_versleutelde_bytes_zijn_niet_gelijk_aan_het_origineel(self) -> None:
        vijftig_netwerk.versleutelde_upload(self.bron, self.doel, "geheim")
        self.assertNotEqual((self.doel / "clip01.mxf.enc").read_bytes(),
                            (self.bron / "clip01.mxf").read_bytes())

    def test_ontsleutelen_met_het_juiste_wachtwoord_stelt_terug(self) -> None:
        vijftig_netwerk.versleutelde_upload(self.bron, self.doel, "geheim")
        terug = self.map / "terug"
        uit = vijftig_netwerk.ontsleutel_upload(self.doel, terug, "geheim")
        self.assertTrue(uit["wachtwoord_klopt"])
        self.assertEqual(uit["aantal"], 2)
        self.assertEqual((terug / "clip01.mxf").read_bytes(), (self.bron / "clip01.mxf").read_bytes())

    def test_ontsleutelen_met_een_verkeerd_wachtwoord_herkent_dat(self) -> None:
        vijftig_netwerk.versleutelde_upload(self.bron, self.doel, "geheim")
        terug = self.map / "terug"
        uit = vijftig_netwerk.ontsleutel_upload(self.doel, terug, "verkeerd")
        self.assertFalse(uit["wachtwoord_klopt"])
        self.assertEqual(uit["aantal"], 0)
        self.assertIn("klopt niet", uit["tekst"])

    def test_een_leeg_wachtwoord_wordt_geweigerd(self) -> None:
        with self.assertRaises(cloud_synchronisatie.SyncError):
            vijftig_netwerk.versleutelde_upload(self.bron, self.doel, "   ")

    def test_een_bron_die_niet_bestaat_wordt_geweigerd(self) -> None:
        with self.assertRaises(cloud_synchronisatie.SyncError):
            vijftig_netwerk.versleutelde_upload(self.map / "bestaat-niet", self.doel, "geheim")


class UploadbewijsTest(unittest.TestCase):
    def setUp(self) -> None:
        self.map = Path(tempfile.mkdtemp())
        self.log = UploadbewijsPerBestand(self.map / "bewijs.jsonl")

    def test_noteer_en_lees_terug(self) -> None:
        self.log.noteer(bestand="clip01.mxf", doel="Werdens/clip01.mxf",
                        sha256="a" * 64, bytes_=1024, dienst="OneDrive",
                        nu=datetime(2026, 12, 14, 22, 0))
        self.log.noteer(bestand="clip02.wav", doel="Werdens/clip02.wav",
                        sha256="b" * 64, nu=datetime(2026, 12, 14, 22, 5))
        regels = self.log.regels()
        self.assertEqual(len(regels), 2)
        self.assertEqual(regels[0]["bestand"], "clip01.mxf")
        self.assertEqual(regels[1]["tijd"], "2026-12-14T22:05:00")

    def test_een_halve_regel_maakt_de_rest_niet_onleesbaar(self) -> None:
        self.log.noteer(bestand="eerste", doel="d/eerste", nu=datetime(2026, 12, 14, 22, 0))
        with self.log.pad.open("a", encoding="utf-8") as uit:
            uit.write('{"tijd": "2026-12-14T22:01:00", "bestand": "half')
        self.log.noteer(bestand="derde", doel="d/derde", nu=datetime(2026, 12, 14, 22, 2))
        self.assertEqual([r["bestand"] for r in self.log.regels()], ["eerste", "derde"])

    def test_exporteer_schrijft_een_spreadsheet(self) -> None:
        self.log.noteer(bestand="clip01.mxf", doel="d/clip01.mxf", sha256="c" * 64,
                        bytes_=100, dienst="S3", nu=datetime(2026, 12, 14, 22, 0))
        uit = self.log.exporteer(self.map / "bewijs.csv")
        self.assertEqual(uit["regels"], 1)
        with Path(uit["pad"]).open(encoding="utf-8") as invoer:
            rijen = list(csv.reader(invoer))
        self.assertEqual(rijen[0][0], "tijd")
        self.assertEqual(rijen[1][1], "clip01.mxf")
        self.assertEqual(rijen[1][3], "c" * 64)

    def test_controleer_wijst_een_afwijking_aan(self) -> None:
        self.log.noteer(bestand="clip01.mxf", doel="d/clip01.mxf", sha256="a" * 64)
        self.log.noteer(bestand="clip02.wav", doel="d/clip02.wav", sha256="b" * 64)
        uit = self.log.controleer({"d/clip01.mxf": "a" * 64, "d/clip02.wav": "ANDERS"})
        self.assertEqual(uit["goed"], ["d/clip01.mxf"])
        self.assertEqual(uit["afwijkend"], ["d/clip02.wav"])
        self.assertEqual(uit["ontbrekend"], [])


class NetwerkshareTest(unittest.TestCase):
    def setUp(self) -> None:
        self.map = Path(tempfile.mkdtemp())
        self.bron = self.map / "bron"
        self.bron.mkdir()
        (self.bron / "clip01.mxf").write_bytes(b"beeld" * 100)
        (self.bron / "clip02.mxf").write_bytes(b"nog meer beeld" * 100)
        self.share = self.map / "redactieserver"
        self.share.mkdir()

    def test_kopieer_naar_share_maakt_een_echte_kopie(self) -> None:
        uit = vijftig_netwerk.kopieer_naar_share(
            [self.bron / "clip01.mxf", self.bron / "clip02.mxf"], self.share)
        self.assertEqual(uit["aantal"], 2)
        self.assertTrue((self.share / "clip01.mxf").is_file())
        self.assertEqual((self.share / "clip01.mxf").read_bytes(),
                         (self.bron / "clip01.mxf").read_bytes())
        self.assertTrue(uit["gekopieerd"][0]["sha256"])

    def test_kopieer_weigert_te_overschrijven_zonder_toestemming(self) -> None:
        (self.share / "clip01.mxf").write_bytes(b"oud")
        uit = vijftig_netwerk.kopieer_naar_share([self.bron / "clip01.mxf"], self.share)
        self.assertEqual(uit["aantal"], 0)
        self.assertEqual(uit["overgeslagen"], ["clip01.mxf"])
        self.assertEqual((self.share / "clip01.mxf").read_bytes(), b"oud")
        met = vijftig_netwerk.kopieer_naar_share([self.bron / "clip01.mxf"], self.share,
                                                 overschrijf=True)
        self.assertEqual(met["aantal"], 1)

    def test_kopieer_weigert_een_share_die_niet_bestaat(self) -> None:
        with self.assertRaises(NotADirectoryError):
            vijftig_netwerk.kopieer_naar_share([self.bron / "clip01.mxf"],
                                               self.map / "bestaat-niet")

    def test_netwerkshare_bestemming_beschrijft_de_map(self) -> None:
        uit = vijftig_netwerk.netwerkshare_bestemming(self.share)
        self.assertTrue(uit["bestaat"])
        self.assertTrue(uit["schrijfbaar"])
        self.assertIn("beschrijfbaar", uit["tekst"])


class BeschrijfTest(unittest.TestCase):
    def test_opties_heten_18_tot_24_zonder_de_afgeronde(self) -> None:
        nummers = [nummer for nummer, _, _ in vijftig_netwerk.OPTIES]
        self.assertEqual(nummers, [18, 19, 20, 22, 24])

    def test_beschrijf_toont_alle_opties(self) -> None:
        tekst = vijftig_netwerk.beschrijf()
        for _, titel, _ in vijftig_netwerk.OPTIES:
            self.assertIn(titel, tekst)
        self.assertIn("50-boek groep C", tekst)


if __name__ == "__main__":
    unittest.main()
