"""Werkruimtes per rol: zelf toevoegen, toewijzen en de mappen afdwingen."""

import tempfile
import unittest
from pathlib import Path

from applicatie.accounts import (
    INGEST_START,
    AccountsStore,
    allowed_views,
    can,
    standaard_werkruimtes,
    werkruimte_capability,
)


class WerkruimteTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.pad = Path(self.tmp.name) / "accounts.json"
        self.store = AccountsStore.load(self.pad)
        self.admin = self.store.setup_admin("Beheerder", "Beheer-Wachtwoord-1")
        self.operator = self.store.create_user("Operator", "operator", "Operator-Wachtwoord-1",
                                               actor=self.admin)

    def tearDown(self):
        self.tmp.cleanup()

    def test_standaardlijst_volgt_de_rechten(self):
        ruimtes = self.store.werkruimtes()
        self.assertEqual(len(ruimtes), 9)
        per_rol = {rol: [ruimte["naam"] for ruimte in self.store.werkruimtes_voor(rol)]
                   for rol in ("beheerder", "operator", "controleur", "kijker")}
        self.assertEqual(len(per_rol["beheerder"]), 9)
        self.assertEqual(per_rol["operator"],
                         ["Overzicht", "Nieuwe ingest", "Kopie controleren", "OneDrive", "Koffers",
                          "Documenten"])
        self.assertEqual(per_rol["controleur"], ["Overzicht", "Kopie controleren", "Koffers",
                                                 "Documenten"])
        self.assertEqual(per_rol["kijker"], ["Overzicht", "Koffers", "Documenten"])
        for rol, namen in per_rol.items():
            self.assertEqual(namen, [label for view, label in
                                     ((ruimte["soort"], ruimte["naam"])
                                      for ruimte in self.store.werkruimtes_voor(rol))])
            self.assertTrue(set(namen))
        # De standaardlijst dekt precies de schermen die de rol volgens zijn rechten mag.
        self.assertEqual([ruimte["soort"] for ruimte in self.store.werkruimtes_voor("kijker")],
                         list(allowed_views("kijker")))

    def test_eigen_werkruimte_toevoegen_en_toewijzen(self):
        ruimte = self.store.werkruimte_toevoegen("Bruiloften", "ingest", bron=r"D:\KAART",
                                                bestemming=r"E:\Archief\Bruiloften",
                                                rollen=["operator"], actor=self.admin)
        self.assertTrue(ruimte["id"].startswith("eigen-"))
        self.assertIn("Bruiloften", [r["naam"] for r in self.store.werkruimtes_voor("operator")])
        self.assertNotIn("Bruiloften", [r["naam"] for r in self.store.werkruimtes_voor("kijker")])
        self.assertEqual(self.store.audit_log()[-1]["action"], "werkruimte toevoegen")
        self.assertIn("Bruiloften", self.store.audit_log()[-1]["target"])
        # De toewijzing verandert en blijft bewaard na opnieuw laden.
        self.store.werkruimte_toevoegen("Nakijken", "verify", rollen=["operator"], actor=self.admin)
        nakijken = self.store.werkruimtes()[-1]
        self.store.werkruimte_rollen(nakijken["id"], ["operator", "controleur"], actor=self.admin)
        with self.assertRaises(ValueError):
            # Een controleur mist het recht om in te nemen; die toewijzing hoort te mislukken.
            self.store.werkruimte_rollen(ruimte["id"], ["operator", "controleur"], actor=self.admin)
        opnieuw = AccountsStore.load(self.pad)
        na = next(r for r in opnieuw.werkruimtes() if r["id"] == ruimte["id"])
        self.assertEqual(na["rollen"], ["operator"])
        self.assertEqual(next(r for r in opnieuw.werkruimtes()
                              if r["id"] == nakijken["id"])["rollen"],
                         ["operator", "controleur"])
        self.assertEqual(len(opnieuw.werkruimtes()), 11)

    def test_rol_zonder_recht_krijgt_geen_innameruimte(self):
        with self.assertRaises(ValueError) as fout:
            self.store.werkruimte_toevoegen("Stiekem", "ingest", rollen=["kijker"], actor=self.admin)
        self.assertIn("Kijker", str(fout.exception))
        self.assertNotIn("Stiekem", [r["naam"] for r in self.store.werkruimtes()])

    def test_alleen_een_beheerder_beheert_werkruimtes(self):
        with self.assertRaises(PermissionError):
            self.store.werkruimte_toevoegen("Bruiloften", "ingest", rollen=["operator"],
                                            actor=self.operator)
        ruimte = self.store.werkruimte_toevoegen("Bruiloften", "ingest", rollen=["operator"],
                                                actor=self.admin)
        with self.assertRaises(PermissionError):
            self.store.werkruimte_rollen(ruimte["id"], [], actor=self.operator)
        with self.assertRaises(PermissionError):
            self.store.werkruimte_verwijderen(ruimte["id"], actor=self.operator)
        geweigerd = [regel for regel in self.store.audit_log() if regel["result"] == "geweigerd"]
        self.assertEqual(len(geweigerd), 3)

    def test_dubbele_naam_en_onbekende_soort_worden_geweigerd(self):
        self.store.werkruimte_toevoegen("Bruiloften", "ingest", rollen=["operator"], actor=self.admin)
        with self.assertRaises(ValueError):
            self.store.werkruimte_toevoegen("bruiloften", "ingest", rollen=["operator"], actor=self.admin)
        with self.assertRaises(ValueError):
            self.store.werkruimte_toevoegen("Iets", "onbekend", actor=self.admin)
        with self.assertRaises(ValueError):
            self.store.werkruimte_toevoegen("   ", "ingest", actor=self.admin)
        self.assertEqual(len(self.store.werkruimtes()), 9 + 1)

    def test_verwijderen_haalt_de_ruimte_weg(self):
        ruimte = self.store.werkruimte_toevoegen("Bruiloften", "ingest", rollen=["operator"],
                                                actor=self.admin)
        self.store.werkruimte_verwijderen(ruimte["id"], actor=self.admin)
        self.assertNotIn("Bruiloften", [r["naam"] for r in self.store.werkruimtes()])
        with self.assertRaises(KeyError):
            self.store.werkruimte(ruimte["id"])

    def test_rechten_blijven_leidend_boven_de_toewijzing(self):
        """Een werkruimte kan een scherm niet openzetten voor een rol die het recht mist."""
        ruimte = self.store.werkruimte_toevoegen("Bruiloften", "ingest", rollen=["operator"],
                                                actor=self.admin)
        # Met de hand een kijker toevoegen mag de rol niets extra geven.
        self.store.werkruimte(ruimte["id"])["rollen"].append("kijker")
        self.assertNotIn("ingest", [r["soort"] for r in self.store.werkruimtes_voor("kijker")])
        self.assertFalse(can("kijker", INGEST_START))
        self.assertEqual(werkruimte_capability("ingest"), INGEST_START)
        self.assertIsNone(werkruimte_capability("overview"))

    def test_mappen_van_een_werkruimte_worden_afgedwongen(self):
        self.assertTrue(self.store.mag_pad("operator", r"D:\waar dan ook"))
        self.store.werkruimte_toevoegen("Bruiloften", "ingest", bron=r"D:\KAART",
                                        bestemming=r"E:\Archief\Bruiloften",
                                        rollen=["operator"], actor=self.admin)
        self.assertTrue(self.store.mag_pad("operator", r"D:\KAART"))
        self.assertTrue(self.store.mag_pad("operator", r"d:\kaart\Sony\A001"))
        self.assertTrue(self.store.mag_pad("operator", "E:/Archief/Bruiloften/CAM-A-001"))
        self.assertFalse(self.store.mag_pad("operator", r"F:\Iets anders"))
        self.assertFalse(self.store.mag_pad("operator", r"D:\KAARTEN"))
        self.assertFalse(self.store.mag_pad("operator", ""))
        # Een rol zonder eigen mappen in zijn werkruimtes is niet beperkt; krijgt die
        # rol dezelfde ruimte, dan geldt dezelfde grens.
        self.assertTrue(self.store.mag_pad("beheerder", r"F:\Iets anders"))
        self.store.werkruimte_rollen(self.store.werkruimtes()[-1]["id"], ["operator", "beheerder"],
                                     actor=self.admin)
        self.assertFalse(self.store.mag_pad("beheerder", r"F:\Iets anders"))
        self.assertTrue(self.store.mag_pad("beheerder", r"D:\KAART\Sony"))

    def test_standaardlijst_heeft_geen_vaste_mappen(self):
        self.assertEqual(self.store.paden_toegestaan("operator"), [])
        for ruimte in standaard_werkruimtes():
            self.assertEqual(ruimte["bron"], "")
            self.assertEqual(ruimte["bestemming"], "")
            self.assertTrue(ruimte["standaard"])


if __name__ == "__main__":
    unittest.main()
