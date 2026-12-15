import tempfile
import unittest
from pathlib import Path

from app_settings import DEFAULTS, SettingsStore


class SettingsTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.pad = Path(self.tmp.name) / "settings.json"

    def tearDown(self):
        self.tmp.cleanup()

    def test_standaardwaarden_zijn_veilig(self):
        store = SettingsStore.load(self.pad)
        self.assertTrue(store.get("auto_upload"))
        self.assertTrue(store.get("require_ingest_confirmation"))
        self.assertEqual(store.get("remote_folder"), "Werdens Media Ingest")
        self.assertEqual(store.get("max_attempts"), 3)
        self.assertFalse(self.pad.exists())

    def test_waarden_worden_bewaard_en_teruggelezen(self):
        store = SettingsStore.load(self.pad)
        store.update(remote_folder="Werdens Media/2026", max_attempts=5, auto_upload=False)
        heropend = SettingsStore.load(self.pad)
        self.assertEqual(heropend.get("remote_folder"), "Werdens Media/2026")
        self.assertEqual(heropend.get("max_attempts"), 5)
        self.assertFalse(heropend.get("auto_upload"))
        self.assertFalse(self.pad.with_suffix(".tmp").exists())

    def test_ongeldige_waarden_worden_geweigerd(self):
        store = SettingsStore.load(self.pad)
        for sleutel, waarde in (("max_attempts", 0), ("max_attempts", 99), ("max_attempts", "drie"),
                                ("check_interval_seconds", 5), ("remote_folder", ""),
                                ("remote_folder", "a" * 100), ("auto_upload", "ja"),
                                ("remote_folder", "Werdens/Media:2026"), ("remote_folder", "../boos"),
                                ("remote_folder", "Werdens//2026")):
            with self.subTest(sleutel=sleutel, waarde=waarde), self.assertRaises(ValueError):
                store.set(sleutel, waarde)

    def test_cloudmap_mag_uit_meerdere_niveaus_bestaan(self):
        store = SettingsStore.load(self.pad)
        store.set("remote_folder", "Werdens Media/2026")
        self.assertEqual(store.get("remote_folder"), "Werdens Media/2026")

    def test_onedrive_map_moet_bestaan(self):
        store = SettingsStore.load(self.pad)
        with self.assertRaises(ValueError):
            store.set("onedrive_root", str(Path(self.tmp.name) / "bestaat-niet"))
        store.set("onedrive_root", self.tmp.name)
        self.assertEqual(store.get("onedrive_root"), self.tmp.name)

    def test_beschadigd_bestand_valt_terug_op_standaardwaarden(self):
        self.pad.write_text('{"max_attempts": 900, "remote_folder": "", "onbekend": 1}', encoding="utf-8")
        store = SettingsStore.load(self.pad)
        self.assertEqual(store.get("max_attempts"), DEFAULTS["max_attempts"])
        self.assertEqual(store.get("remote_folder"), DEFAULTS["remote_folder"])

    def test_onedrive_map_wordt_automatisch_gezocht_als_er_niets_is_ingesteld(self):
        store = SettingsStore.load(self.pad)
        gevonden = Path(self.tmp.name) / "OneDrive"
        gevonden.mkdir()
        self.assertEqual(store.resolved_onedrive_root(detector=lambda: gevonden), gevonden)
        store.set("onedrive_root", self.tmp.name)
        self.assertEqual(store.resolved_onedrive_root(detector=lambda: gevonden), Path(self.tmp.name))

    def test_ingestelde_map_die_verdwenen_is_geeft_niets_terug(self):
        store = SettingsStore.load(self.pad)
        store.set("onedrive_root", self.tmp.name)
        weg = Path(self.tmp.name) / "weg"
        store.data["onedrive_root"] = str(weg)
        self.assertIsNone(store.resolved_onedrive_root(detector=lambda: None))

    def test_onbekende_instelling_wordt_geweigerd(self):
        store = SettingsStore.load(self.pad)
        with self.assertRaises(KeyError):
            store.set("bestaat_niet", 1)


if __name__ == "__main__":
    unittest.main()
