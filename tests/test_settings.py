import socket
import tempfile
import unittest
from pathlib import Path

from applicatie.app_settings import DEFAULTS, SettingsStore


def _vrije_poort() -> int:
    """Een poort die nu vrij is, zodat een test geen vaste poort bezet hoeft te houden."""
    with socket.socket() as doos:
        doos.bind(("127.0.0.1", 0))
        return doos.getsockname()[1]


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


class KofferDoelRechtenTests(unittest.TestCase):
    """Alleen een beheerder mag het doel (de website) en de sleutel van deze koffer zetten.

    Het doel bepaalt waarnaar de koffer zijn stand stuurt; een niet-beheerder hoort daar niet aan
    te komen. De weigering hoort in de opslaglaag te zitten, niet alleen op het scherm.
    """

    def setUp(self):
        self.tijdelijk = tempfile.TemporaryDirectory()
        self.pad = Path(self.tijdelijk.name) / "settings.json"
        self.store = SettingsStore(self.pad)

    def tearDown(self):
        self.tijdelijk.cleanup()

    def test_een_beheerder_mag_het_doel_en_de_sleutel_bewaren(self):
        self.store.update(rol="beheerder", koffer_meld_adres="https://studio.example/meld",
                          koffer_meld_sleutel="geheim-1")
        heropend = SettingsStore.load(self.pad)
        self.assertEqual(heropend.get("koffer_meld_adres"), "https://studio.example/meld")
        self.assertEqual(heropend.get("koffer_meld_sleutel"), "geheim-1")

    def test_een_niet_beheerder_krijgt_een_weigering(self):
        self.store.set("koffer_meld_adres", "192.168.1.5")
        for rol in ("operator", "controleur", "kijker"):
            with self.subTest(rol=rol), self.assertRaises(PermissionError):
                self.store.update(rol=rol, koffer_meld_adres="10.0.0.9")
            with self.subTest(rol=rol, sleutel=True), self.assertRaises(PermissionError):
                self.store.update(rol=rol, koffer_meld_sleutel="anders")
        self.assertEqual(self.store.get("koffer_meld_adres"), "192.168.1.5",
                         "een geweigerde bewaaractie laat de oude waarde staan")

    def test_zonder_rol_wordt_het_doel_geweigerd(self):
        with self.assertRaises(PermissionError):
            self.store.update(koffer_meld_adres="10.0.0.9")

    def test_de_weigering_noemt_de_regel_erbij(self):
        with self.assertRaises(PermissionError) as context:
            self.store.update(rol="kijker", koffer_meld_adres="10.0.0.9")
        self.assertIn("beheerder", str(context.exception))

    def test_andere_instellingen_blijven_vrij_voor_een_niet_beheerder(self):
        self.store.update(rol="operator", remote_folder="Werdens Media/2026", max_attempts=5)
        self.assertEqual(self.store.get("remote_folder"), "Werdens Media/2026")
        self.assertEqual(self.store.get("max_attempts"), 5)

    def test_alleen_de_beheerder_heeft_het_recht(self):
        from applicatie.accounts import KOFFER_DOEL, can

        self.assertTrue(can("beheerder", KOFFER_DOEL))
        for rol in ("operator", "controleur", "kijker"):
            self.assertFalse(can(rol, KOFFER_DOEL), rol)


class KofferDoelUrlVormenTests(unittest.TestCase):
    """De website mag een kaal adres, een adres met poort of een volledige url met pad zijn."""

    def setUp(self):
        self.tijdelijk = tempfile.TemporaryDirectory()
        self.pad = Path(self.tijdelijk.name) / "settings.json"
        self.store = SettingsStore(self.pad)

    def tearDown(self):
        self.tijdelijk.cleanup()

    def test_een_kaal_adres_krijgt_het_standaardpad_en_de_meldpoort(self):
        from applicatie.koffermeldpunt import meld_url

        self.store.update(rol="beheerder", koffer_meld_adres="192.168.1.10")
        bewaard = self.store.get("koffer_meld_adres")
        self.assertEqual(bewaard, "192.168.1.10")
        self.assertEqual(meld_url(bewaard), "http://192.168.1.10:8090/meld")

    def test_een_adres_met_poort_blijft_zijn_poort_houden(self):
        from applicatie.koffermeldpunt import meld_url

        self.store.update(rol="beheerder", koffer_meld_adres="studio.example:9000")
        self.assertEqual(meld_url(self.store.get("koffer_meld_adres")),
                         "http://studio.example:9000/meld")

    def test_een_volledige_website_met_pad_blijft_staan(self):
        from applicatie.koffermeldpunt import meld_url

        self.store.update(rol="beheerder", koffer_meld_adres="https://studio.example/koffer/meld")
        bewaard = self.store.get("koffer_meld_adres")
        self.assertEqual(bewaard, "https://studio.example/koffer/meld")
        self.assertEqual(meld_url(bewaard), "https://studio.example/koffer/meld")

    def test_een_onbruikbare_website_wordt_met_uitleg_geweigerd(self):
        with self.assertRaises(ValueError) as context:
            self.store.update(rol="beheerder", koffer_meld_adres="x" * 300)
        self.assertIn("koffer_meld_adres", str(context.exception))


class ProefberichtEerlijkeFoutTests(unittest.TestCase):
    """Een proefbericht naar een onbereikbaar doel geeft een eerlijke reden en gooit niets."""

    def test_een_onbereikbaar_doel_geeft_een_eerlijke_reden(self):
        from applicatie.koffermeldpunt import meld_status
        from applicatie.kofferstatus import bouw_status

        uitkomst = meld_status(
            bouw_status(machine="Koffer-Proef", activiteit="proefmelding"),
            f"127.0.0.1:{_vrije_poort()}")
        self.assertFalse(uitkomst["gemeld"])
        self.assertTrue(uitkomst["url"].startswith("http://127.0.0.1:"))
        self.assertTrue(uitkomst.get("reden"))
        self.assertNotIn("code", uitkomst, "een onbereikbaar doel heeft geen HTTP-code")


if __name__ == "__main__":
    unittest.main()
