import tempfile
import unittest
from pathlib import Path

from applicatie.app_settings import DEFAULTS, SettingsStore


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


class RobuustheidInstellingenTests(unittest.TestCase):
    """Het robuustheidsblok heeft eigen instellingen met eigen grenzen."""

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.pad = Path(self.tmp.name) / "settings.json"
        self.store = SettingsStore.load(self.pad)

    def tearDown(self):
        self.tmp.cleanup()

    def test_standaard_veilig(self):
        self.assertTrue(self.store.get("skip_system_files"))
        self.assertTrue(self.store.get("resume_incomplete"))
        self.assertEqual(self.store.get("file_delay_seconds"), 0)
        self.assertEqual(self.store.get("max_megabytes_per_second"), 0)

    def test_grenzen_worden_bewaakt(self):
        for sleutel, waarde in (("file_delay_seconds", -1), ("file_delay_seconds", 61),
                                ("file_delay_seconds", True), ("max_megabytes_per_second", -1),
                                ("max_megabytes_per_second", 20001)):
            with self.assertRaises(ValueError):
                self.store.set(sleutel, waarde)

    def test_bewaren_en_teruglezen(self):
        self.store.update(file_delay_seconds=2, max_megabytes_per_second=180, skip_system_files=False,
                          resume_incomplete=False)
        heropend = SettingsStore.load(self.pad)
        self.assertEqual(heropend.get("file_delay_seconds"), 2)
        self.assertEqual(heropend.get("max_megabytes_per_second"), 180)
        self.assertFalse(heropend.get("skip_system_files"))
        self.assertFalse(heropend.get("resume_incomplete"))


class KofferLocatieInstellingenTests(unittest.TestCase):
    """De plaats van deze koffer: losse waarden kloppen, en het paar moet kloppen.

    De plaats gaat mee in elk statusbericht, dus een half ingevulde plaats is erger dan geen plaats:
    de studio zou dan een koffer volgen zonder te weten waar hij staat terwijl de gebruiker denkt dat
    hij het heeft ingevuld.
    """

    def setUp(self):
        self.tijdelijk = tempfile.TemporaryDirectory()
        self.pad = Path(self.tijdelijk.name) / "settings.json"
        self.store = SettingsStore(self.pad)

    def tearDown(self):
        self.tijdelijk.cleanup()

    def test_een_plaats_wordt_bewaard_en_teruggelezen(self):
        self.store.update(locatie_naam="Set 2 — Hilversum", locatie_adres="Studio Hilversum",
                          locatie_lat="52,0907", locatie_lon="5.1214")
        heropend = SettingsStore.load(self.pad)
        self.assertEqual(heropend.get("locatie_naam"), "Set 2 — Hilversum")
        self.assertEqual(heropend.get("locatie_lat"), "52.0907", "de komma wordt naar een punt omgezet")

    def test_een_halve_plaats_wordt_geweigerd(self):
        with self.assertRaises(ValueError):
            self.store.update(locatie_lat="52.0907")

    def test_een_onleesbare_of_onmogelijke_coordinaat_wordt_geweigerd(self):
        with self.assertRaises(ValueError):
            self.store.update(locatie_lat="abc", locatie_lon="5.1")
        with self.assertRaises(ValueError):
            self.store.update(locatie_lat="95", locatie_lon="5.1")
        with self.assertRaises(ValueError):
            self.store.update(locatie_lat="52", locatie_lon="181")

    def test_lege_coordinaten_mogen(self):
        self.store.update(locatie_naam="Set 2", locatie_lat="", locatie_lon="")
        self.assertEqual(self.store.get("locatie_naam"), "Set 2")

    def test_een_geweigerde_plaats_laat_de_oude_waarde_staan(self):
        self.store.update(locatie_lat="52.0907", locatie_lon="5.1214")
        with self.assertRaises(ValueError):
            self.store.update(locatie_lat="95", locatie_lon="5.1214")
        self.assertEqual(self.store.get("locatie_lat"), "52.0907")


if __name__ == "__main__":
    unittest.main()
