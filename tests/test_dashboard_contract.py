import unittest

import dashboard_ui
from accounts import allowed_views
from dashboard_ui import VIEWS, MediaIngestDashboard


class DashboardContractTests(unittest.TestCase):
    def test_ingestscherm_heeft_robuustheidsbediening(self):
        for naam in ("_start_ruimteprognose", "_toggle_pauze", "_stop_ingest", "_tempo_tekst"):
            self.assertTrue(callable(getattr(MediaIngestDashboard, naam, None)),
                            f"het dashboard mist {naam}")
        self.assertTrue(callable(getattr(dashboard_ui, "_grootte", None)))

    def test_dashboard_exposes_alle_schermen(self):
        names = dict(VIEWS)
        self.assertEqual(set(names), {"overview", "ingest", "verify", "onedrive",
                                      "documents", "settings", "users", "audit"})
        self.assertEqual(names["ingest"], "Nieuwe ingest")
        self.assertEqual(names["verify"], "Kopie controleren")
        self.assertEqual(names["onedrive"], "OneDrive")
        self.assertEqual(names["users"], "Gebruikers")
        self.assertEqual(names["settings"], "Instellingen")
        self.assertEqual(names["audit"], "Logboek")
        self.assertEqual(len(VIEWS), len(names))

    def test_elke_rol_ziet_alleen_toegestane_schermen(self):
        zichtbaar = {rol: [view for view, _ in VIEWS if view in allowed_views(rol)]
                     for rol in ("beheerder", "operator", "controleur", "kijker")}
        self.assertEqual(len(zichtbaar["beheerder"]), len(VIEWS))
        self.assertEqual(zichtbaar["operator"], ["overview", "ingest", "verify", "onedrive", "documents"])
        self.assertEqual(zichtbaar["controleur"], ["overview", "verify", "documents"])
        self.assertEqual(zichtbaar["kijker"], ["overview", "documents"])
        for rol in ("operator", "controleur", "kijker"):
            self.assertNotIn("users", zichtbaar[rol])
            self.assertNotIn("settings", zichtbaar[rol])
            self.assertNotIn("audit", zichtbaar[rol])


if __name__ == "__main__":
    unittest.main()
