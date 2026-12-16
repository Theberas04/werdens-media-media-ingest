import tempfile
import unittest
from pathlib import Path

from doorgifte.onedrive import (
    STATUS_MISLUKT,
    STATUS_VOLTOOID,
    STATUS_WACHTEND,
    UploadError,
    UploadQueue,
    detect_onedrive_root,
    is_online,
    upload_copy,
)
from werdens_media_ingest import ingest_card, verify_manifest


class DetectieTests(unittest.TestCase):
    def test_onedrive_map_wordt_uit_de_omgeving_gehaald(self):
        with tempfile.TemporaryDirectory() as tmp:
            self.assertEqual(detect_onedrive_root(env={"OneDrive": tmp}), Path(tmp))

    def test_onedrive_map_wordt_in_de_thuismap_gezocht(self):
        with tempfile.TemporaryDirectory() as tmp:
            (Path(tmp) / "OneDrive").mkdir()
            self.assertEqual(detect_onedrive_root(env={}, home=tmp), Path(tmp) / "OneDrive")

    def test_zonder_onedrive_map_geen_resultaat(self):
        with tempfile.TemporaryDirectory() as tmp:
            self.assertIsNone(detect_onedrive_root(env={}, home=tmp))

    def test_onlinecontrole_ziet_een_gesloten_poort(self):
        self.assertFalse(is_online(hosts=(("127.0.0.1", 9),), timeout=0.2))


class UploadTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        root = Path(self.tmp.name)
        self.card = root / "kaart"
        self.a, self.b = root / "ssd-a", root / "ssd-b"
        for folder in (self.card, self.a, self.b):
            folder.mkdir()
        (self.card / "clip.mov").write_bytes(b"camera" * 200)
        result = ingest_card(self.card, [self.a, self.b], "CAM-A-001", "Pilot draaidag 1")
        self.bron = Path(result["destinations"][0])
        self.onedrive = root / "onedrive"

    def tearDown(self):
        self.tmp.cleanup()

    def test_upload_kopieert_en_verifieert_een_gecontroleerde_map(self):
        doel = self.onedrive / "Werdens Media Ingest" / "Pilot draaidag 1" / "CAM-A-001"
        rapport = upload_copy(self.bron, doel)
        self.assertEqual(rapport["status"], "geüpload")
        self.assertEqual(rapport["files"], 2)
        self.assertEqual(verify_manifest(doel / "WERDENS_MEDIA_SHA256.json")["status"], "verified")
        self.assertTrue((self.bron / "clip.mov").is_file())
        self.assertFalse(list(doel.parent.glob("*.incomplete-*")))

    def test_upload_weigert_een_bestaand_doel(self):
        doel = self.onedrive / "bestaat-al"
        doel.mkdir(parents=True)
        with self.assertRaises(UploadError):
            upload_copy(self.bron, doel)
        self.assertEqual(list(doel.iterdir()), [])

    def test_upload_weigert_een_gewijzigde_bron_en_laat_niets_achter(self):
        (self.bron / "clip.mov").write_bytes(b"stiekem gewijzigd")
        doel = self.onedrive / "doel"
        with self.assertRaises(UploadError):
            upload_copy(self.bron, doel)
        self.assertFalse(doel.exists())
        self.assertFalse(list(self.onedrive.glob("*.incomplete-*")) if self.onedrive.exists() else [])

    def test_upload_weigert_een_map_zonder_manifest(self):
        kaal = Path(self.tmp.name) / "kaal"
        kaal.mkdir()
        with self.assertRaises(UploadError):
            upload_copy(kaal, self.onedrive / "doel")


class WachtrijTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        root = Path(self.tmp.name)
        self.card = root / "kaart"
        self.a, self.b = root / "ssd-a", root / "ssd-b"
        for folder in (self.card, self.a, self.b):
            folder.mkdir()
        (self.card / "clip.mov").write_bytes(b"camera" * 200)
        result = ingest_card(self.card, [self.a, self.b], "CAM-A-001", "Pilot draaidag 1")
        self.bron = Path(result["destinations"][0])
        self.onedrive = root / "onedrive"
        self.onedrive.mkdir()
        self.queuepad = root / "uploadqueue.json"

    def tearDown(self):
        self.tmp.cleanup()

    def maak(self, **kwargs) -> UploadQueue:
        return UploadQueue.load(self.queuepad, onedrive_root=self.onedrive, **kwargs)

    def test_alleen_een_gecontroleerde_map_komt_in_de_wachtrij(self):
        queue = self.maak()
        taak = queue.add(self.bron, card_id="CAM-A-001", shoot="Pilot draaidag 1")
        self.assertEqual(taak["status"], STATUS_WACHTEND)
        with self.assertRaises(UploadError):
            queue.add(self.bron, card_id="CAM-A-001", shoot="Pilot draaidag 1")
        kaal = Path(self.tmp.name) / "kaal"
        kaal.mkdir()
        with self.assertRaises(UploadError):
            queue.add(kaal, card_id="X", shoot="Y")

    def test_offline_kost_geen_poging(self):
        queue = self.maak()
        taak = queue.add(self.bron, card_id="CAM-A-001", shoot="Pilot draaidag 1")
        rapport = queue.run_pending(online=False)
        self.assertEqual(rapport["uploaded"], 0)
        self.assertEqual(rapport["waiting"], 1)
        self.assertEqual(queue.find(taak["id"])["attempts"], 0)
        self.assertEqual(queue.find(taak["id"])["status"], STATUS_WACHTEND)

    def test_online_upload_verplaatst_de_taak_naar_voltooid(self):
        queue = self.maak()
        taak = queue.add(self.bron, card_id="CAM-A-001", shoot="Pilot draaidag 1")
        rapport = queue.run_pending(online=True)
        self.assertEqual((rapport["uploaded"], rapport["failed"], rapport["waiting"]), (1, 0, 0))
        klaar = queue.find(taak["id"])
        self.assertEqual(klaar["status"], STATUS_VOLTOOID)
        self.assertEqual(klaar["files"], 2)
        self.assertTrue(klaar["completed_utc"])
        doel = self.onedrive / "Werdens Media Ingest" / "Pilot draaidag 1" / "CAM-A-001"
        self.assertEqual(verify_manifest(doel / "WERDENS_MEDIA_SHA256.json")["status"], "verified")

    def test_zonder_onedrive_map_wordt_niets_geprobeerd(self):
        queue = UploadQueue.load(self.queuepad, onedrive_root=None)
        queue.add(self.bron, card_id="CAM-A-001", shoot="Pilot draaidag 1")
        rapport = queue.run_pending(online=True)
        self.assertFalse(rapport["configured"])
        self.assertEqual(rapport["uploaded"], 0)
        self.assertEqual(queue.pending()[0]["attempts"], 0)

    def test_mislukte_upload_telt_pogingen_en_eindigt_als_mislukt(self):
        queue = self.maak(max_attempts=2)

        def kapot(bron, doel):
            raise OSError("schijf vol")

        taak = queue.add(self.bron, card_id="CAM-A-001", shoot="Pilot draaidag 1")
        eerste = queue.run_pending(online=True, uploader=kapot)
        self.assertEqual(eerste["failed"], 1)
        self.assertIn("schijf vol", queue.find(taak["id"])["last_error"])
        self.assertEqual(queue.find(taak["id"])["status"], STATUS_WACHTEND)
        queue.run_pending(online=True, uploader=kapot)
        self.assertEqual(queue.find(taak["id"])["status"], STATUS_MISLUKT)
        self.assertEqual(queue.find(taak["id"])["attempts"], 2)
        derde = queue.run_pending(online=True, uploader=kapot)
        self.assertEqual(derde["failed"], 0)

    def test_handmatig_opnieuw_proberen_na_mislukken(self):
        queue = self.maak(max_attempts=1)
        taak = queue.add(self.bron, card_id="CAM-A-001", shoot="Pilot draaidag 1")
        queue.run_pending(online=True, uploader=lambda bron, doel: (_ for _ in ()).throw(OSError("stuk")))
        self.assertEqual(queue.find(taak["id"])["status"], STATUS_MISLUKT)
        queue.reset(taak["id"])
        self.assertEqual(queue.find(taak["id"])["status"], STATUS_WACHTEND)
        self.assertEqual(queue.run_pending(online=True)["uploaded"], 1)

    def test_wachtrij_blijft_bewaard_tussen_sessies(self):
        queue = self.maak()
        taak = queue.add(self.bron, card_id="CAM-A-001", shoot="Pilot draaidag 1")
        heropend = self.maak()
        self.assertEqual(heropend.find(taak["id"])["source"], str(self.bron))
        self.assertFalse(self.queuepad.with_suffix(".tmp").exists())

    def test_doelmap_houdt_leesbare_mapnaam_en_veilige_submappen(self):
        queue = self.maak()
        taak = queue.add(self.bron, card_id="CAM A/001", shoot="Pilot: draaidag 1")
        doel = queue.remote_target(queue.find(taak["id"]))
        self.assertEqual(doel.parent.parent.name, "Werdens Media Ingest")
        self.assertNotIn("/", doel.name)


if __name__ == "__main__":
    unittest.main()
