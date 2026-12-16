"""Tests voor groep D (50-boek 25-31): accounts en rechten."""
from __future__ import annotations

import tempfile
import unittest
from datetime import datetime, timezone
from pathlib import Path

from applicatie import accounts
from werkspoor import vijftig_rechten as rechten
class EigenRollenTest(unittest.TestCase):
    def test_rol_wordt_uit_losse_rechten_gebouwd_en_getoetst(self) -> None:
        rol = rechten.stel_rol_samen(
            "Inslager", [accounts.INGEST_START, accounts.VERIFY_RUN],
            label="Inslager", beschrijving="Neemt kaarten in en controleert de kopie.")
        self.assertTrue(rechten.rol_mag(rol, accounts.INGEST_START))
        self.assertTrue(rechten.rol_mag(rol, accounts.VERIFY_RUN))
        self.assertFalse(rechten.rol_mag(rol, accounts.SETTINGS_MANAGE))

    def test_eigen_rol_kan_op_een_bestaande_rol_voortbouwen(self) -> None:
        rol = rechten.stel_rol_samen("Controleur-plus", [accounts.ONEDRIVE_UPLOAD],
                                     basis="controleur")
        # Wat de controleur al mocht, blijft; het nieuwe recht komt erbij.
        self.assertTrue(rechten.rol_mag(rol, accounts.VERIFY_RUN))
        self.assertTrue(rechten.rol_mag(rol, accounts.DOCUMENTS_OPEN))
        self.assertTrue(rechten.rol_mag(rol, accounts.ONEDRIVE_UPLOAD))
        self.assertFalse(rechten.rol_mag(rol, accounts.SETTINGS_MANAGE))

    def test_rol_mag_werkt_ook_op_een_vaste_rolnaam(self) -> None:
        self.assertTrue(rechten.rol_mag("operator", accounts.INGEST_START))
        self.assertFalse(rechten.rol_mag("operator", accounts.SETTINGS_MANAGE))

    def test_onbekend_recht_wordt_geweigerd(self) -> None:
        with self.assertRaises(ValueError):
            rechten.stel_rol_samen("Fout", ["bestaat.niet"])

    def test_een_lege_naam_of_een_enkele_tekst_wordt_geweigerd(self) -> None:
        with self.assertRaises(ValueError):
            rechten.stel_rol_samen("", [accounts.DOCUMENTS_OPEN])
        with self.assertRaises(ValueError):
            rechten.stel_rol_samen("Fout", accounts.DOCUMENTS_OPEN)  # tekst, geen lijst

    def test_rol_beschrijf_toont_de_rechten(self) -> None:
        rol = rechten.stel_rol_samen("Kijker-plus", [accounts.DOCUMENTS_OPEN])
        tekst = rechten.rol_beschrijf(rol)
        self.assertIn("Kijker-plus", tekst)
        self.assertIn("Documenten lezen", tekst)


class TweedeFactorTest(unittest.TestCase):
    def setUp(self) -> None:
        self.map = Path(tempfile.mkdtemp())
        self.factor = rechten.TweedeFactor(self.map / "tweedefactor.json")

    def test_juiste_en_foute_pincode(self) -> None:
        gegeven = self.factor.instellen("Tom", apparaat="kaartlezer-1", pin="4821")
        self.assertEqual(gegeven["pin"], "4821")
        self.assertTrue(self.factor.controleer("Tom", "4821"))
        self.assertFalse(self.factor.controleer("Tom", "0000"))

    def test_factor_vereist_en_uitschakelen(self) -> None:
        self.assertFalse(self.factor.vereist("Tom"))
        self.factor.instellen("Tom", pin="4821")
        self.assertTrue(self.factor.vereist("Tom"))
        self.factor.uitschakelen("Tom")
        self.assertFalse(self.factor.vereist("Tom"))

    def test_zonder_factor_volgt_een_fout(self) -> None:
        with self.assertRaises(KeyError):
            self.factor.controleer("Sanne", "1234")

    def test_te_veel_pogingen_blokkeert_de_factor(self) -> None:
        self.factor.instellen("Tom", pin="4821")
        for _ in range(rechten.accounts_sleutels.PIN_POGINGEN):
            self.assertFalse(self.factor.controleer("Tom", "9999"))
        with self.assertRaises(PermissionError):
            self.factor.controleer("Tom", "4821")

    def test_een_korte_pincode_wordt_geweigerd(self) -> None:
        with self.assertRaises(ValueError):
            self.factor.instellen("Tom", pin="12")


class WachtwoordverloopTest(unittest.TestCase):
    def _user(self, gewijzigd: str) -> dict:
        return {"display_name": "Tom", "password_changed_at": gewijzigd}

    def test_oud_wachtwoord_is_verlopen(self) -> None:
        user = self._user("2024-01-01T00:00:00+00:00")
        uit = rechten.verloopcontrole(user, nu=datetime(2026, 12, 16, tzinfo=timezone.utc))
        self.assertTrue(uit["verlopen"])
        self.assertGreater(uit["dagen_oud"], 365)
        self.assertIn("vervangen", uit["tekst"])

    def test_recent_wachtwoord_is_nog_geldig(self) -> None:
        user = self._user("2026-12-01T00:00:00+00:00")
        uit = rechten.verloopcontrole(user, nu=datetime(2026, 12, 16, tzinfo=timezone.utc))
        self.assertFalse(uit["verlopen"])
        self.assertEqual(uit["dagen_oud"], 15)
        self.assertIn("nog", uit["tekst"])

    def test_zonder_wijzigingsdatum_wordt_niets_verzonnen(self) -> None:
        uit = rechten.verloopcontrole({"display_name": "Tom"})
        self.assertFalse(uit["verlopen"])
        self.assertIsNone(uit["dagen_oud"])
        self.assertIn("niet te beoordelen", uit["tekst"])

    def test_moet_wachtwoord_wijzigen_volgt_dezelfde_regel(self) -> None:
        oud = self._user("2020-01-01T00:00:00+00:00")
        nieuw = self._user("2026-12-10T00:00:00+00:00")
        nu = datetime(2026, 12, 16, tzinfo=timezone.utc)
        self.assertTrue(rechten.moet_wachtwoord_wijzigen(oud, nu=nu))
        self.assertFalse(rechten.moet_wachtwoord_wijzigen(nieuw, nu=nu))


class ToegangsroosterTest(unittest.TestCase):
    def setUp(self) -> None:
        self.map = Path(tempfile.mkdtemp())
        self.rooster = rechten.Toegangsrooster(self.map / "rooster.json")

    def test_binnen_het_venster_is_toegang_er(self) -> None:
        self.rooster.zet("Tom", dagen=(0, 1, 2, 3, 4), van="08:00", tot="18:00")
        # donderdag 17 december 2026, 10:00
        uit = self.rooster.toets("Tom", nu=datetime(2026, 12, 17, 10, 0))
        self.assertTrue(uit["toegestaan"])
        self.assertTrue(self.rooster.mag("Tom", nu=datetime(2026, 12, 17, 10, 0)))

    def test_buiten_de_uren_is_geen_toegang(self) -> None:
        self.rooster.zet("Tom", dagen=(0, 1, 2, 3, 4), van="08:00", tot="18:00")
        uit = self.rooster.toets("Tom", nu=datetime(2026, 12, 17, 22, 0))
        self.assertFalse(uit["toegestaan"])
        self.assertIn("Buiten het tijdvenster", uit["tekst"])

    def test_op_een_andere_weekdag_is_geen_toegang(self) -> None:
        self.rooster.zet("Tom", dagen=(0, 1, 2, 3, 4))  # werkdagen
        uit = self.rooster.toets("Tom", nu=datetime(2026, 12, 19, 10, 0))  # zaterdag
        self.assertFalse(uit["toegestaan"])

    def test_gebruiker_zonder_venster_komt_er_niet_in(self) -> None:
        uit = self.rooster.toets("Sanne", nu=datetime(2026, 12, 17, 10, 0))
        self.assertFalse(uit["toegestaan"])
        self.assertIn("Geen tijdvenster", uit["tekst"])

    def test_een_onmogelijk_venster_wordt_geweigerd(self) -> None:
        with self.assertRaises(ValueError):
            self.rooster.zet("Tom", van="18:00", tot="08:00")


class GastaccountTest(unittest.TestCase):
    def test_gast_mag_lezen_maar_niets_wijzigen(self) -> None:
        gast = rechten.maak_gastaccount("Klant X")
        self.assertTrue(rechten.gast_mag(gast, accounts.DOCUMENTS_OPEN))
        self.assertFalse(rechten.gast_mag(gast, accounts.INGEST_START))
        self.assertFalse(rechten.gast_mag(gast, accounts.SETTINGS_MANAGE))
        self.assertFalse(rechten.gast_mag(gast, accounts.USERS_MANAGE))

    def test_een_wijzigende_handeling_wordt_geweigerd(self) -> None:
        gast = rechten.maak_gastaccount("Klant X")
        rechten.gast_controleer(gast, accounts.DOCUMENTS_OPEN)  # mag
        with self.assertRaises(PermissionError):
            rechten.gast_controleer(gast, accounts.INGEST_START)

    def test_gastaccount_kan_verlopen(self) -> None:
        gast = rechten.maak_gastaccount("Klant X", geldig_tot="2026-12-31")
        binnen = rechten.gast_toegang(gast, nu=datetime(2026, 12, 16, tzinfo=timezone.utc))
        self.assertTrue(binnen["toegestaan"])
        later = rechten.gast_toegang(gast, nu=datetime(2027, 1, 2, tzinfo=timezone.utc))
        self.assertFalse(later["toegestaan"])
        self.assertIn("verlopen", later["tekst"])

    def test_een_lege_naam_wordt_geweigerd(self) -> None:
        with self.assertRaises(ValueError):
            rechten.maak_gastaccount("   ")


class ProductietoewijzingTest(unittest.TestCase):
    def setUp(self) -> None:
        self.map = Path(tempfile.mkdtemp())
        self.toewijzing = rechten.Productietoewijzing(self.map / "toewijzing.json")

    def test_toewijzen_en_toetsen(self) -> None:
        self.toewijzing.toewijzen("Tom", "Draaidag-A")
        self.toewijzing.toewijzen("Tom", "Draaidag-B")
        self.assertEqual(self.toewijzing.producties_voor("Tom"),
                         ["Draaidag-A", "Draaidag-B"])
        self.assertTrue(self.toewijzing.toegewezen("Tom", "Draaidag-A"))
        self.assertFalse(self.toewijzing.toegewezen("Tom", "Draaidag-C"))

    def test_zichtbaar_laat_alleen_eigen_producties_over(self) -> None:
        self.toewijzing.toewijzen("Tom", "Draaidag-A")
        self.toewijzing.toewijzen("Sanne", "Draaidag-B")
        alle = ["Draaidag-A", "Draaidag-B", "Draaidag-C"]
        self.assertEqual(self.toewijzing.zichtbaar("Tom", alle), ["Draaidag-A"])
        self.assertEqual(self.toewijzing.zichtbaar("Sanne", alle), ["Draaidag-B"])

    def test_intrekken_haalt_de_toewijzing_weg(self) -> None:
        self.toewijzing.toewijzen("Tom", "Draaidag-A")
        self.toewijzing.intrekken("Tom", "Draaidag-A")
        self.assertFalse(self.toewijzing.toegewezen("Tom", "Draaidag-A"))

    def test_een_onbekende_toewijzing_wordt_geweigerd(self) -> None:
        with self.assertRaises(KeyError):
            self.toewijzing.intrekken("Tom", "Draaidag-Z")


class ProductierechtenTest(unittest.TestCase):
    def setUp(self) -> None:
        self.map = Path(tempfile.mkdtemp())
        self.rechten_per = rechten.Productierechten(self.map / "productierechten.json")

    def test_upload_wel_voor_de_ene_en_niet_voor_de_andere_productie(self) -> None:
        # De operator mag standaard uploaden; op productie B wordt dat ingetrokken.
        self.assertTrue(self.rechten_per.mag("Tom", "Productie-A", accounts.ONEDRIVE_UPLOAD,
                                             rol="operator"))
        self.rechten_per.zet("Tom", "Productie-B", accounts.ONEDRIVE_UPLOAD, toestaan=False)
        self.assertFalse(self.rechten_per.mag("Tom", "Productie-B", accounts.ONEDRIVE_UPLOAD,
                                              rol="operator"))

    def test_een_uitzondering_gaat_voor_de_rol(self) -> None:
        # De rol controleur heeft geen upload; voor deze productie wordt het toegekend.
        self.assertFalse(self.rechten_per.mag("Tom", "Productie-C", accounts.ONEDRIVE_UPLOAD,
                                              rol="controleur"))
        self.rechten_per.zet("Tom", "Productie-C", accounts.ONEDRIVE_UPLOAD, toestaan=True)
        self.assertTrue(self.rechten_per.mag("Tom", "Productie-C", accounts.ONEDRIVE_UPLOAD,
                                             rol="controleur"))

    def test_zonder_rol_of_basis_telt_het_recht_als_niet_toegekend(self) -> None:
        self.assertFalse(self.rechten_per.mag("Tom", "Productie-A", accounts.ONEDRIVE_UPLOAD))

    def test_een_eigen_rol_als_basis_wordt_gebruikt(self) -> None:
        eigen = rechten.stel_rol_samen("Uploader", [accounts.ONEDRIVE_UPLOAD])
        self.assertTrue(self.rechten_per.mag("Tom", "Productie-A", accounts.ONEDRIVE_UPLOAD,
                                             basis=eigen))

    def test_onbekend_recht_wordt_geweigerd(self) -> None:
        with self.assertRaises(ValueError):
            self.rechten_per.zet("Tom", "Productie-A", "bestaat.niet", toestaan=True)

    def test_uitzondering_geeft_toegekend_en_geweigerd_terug(self) -> None:
        self.rechten_per.zet("Tom", "Productie-A", accounts.ONEDRIVE_UPLOAD, toestaan=False)
        uit = self.rechten_per.uitzondering("Tom", "Productie-A")
        self.assertEqual(uit["geweigerd"], [accounts.ONEDRIVE_UPLOAD])
        self.assertEqual(uit["toegekend"], [])


class OverzichtTest(unittest.TestCase):
    def test_alle_opties_staan_in_de_tabel(self) -> None:
        self.assertEqual(len(rechten.OPTIES), 7)
        self.assertEqual([rij[0] for rij in rechten.OPTIES], [25, 26, 27, 28, 29, 30, 31])

    def test_beschrijf_noemt_de_opties_en_de_rechten(self) -> None:
        tekst = rechten.beschrijf()
        self.assertIn("Eigen rollen samenstellen", tekst)
        self.assertIn("Rechten per productie", tekst)
        self.assertIn("stel_rol_samen", tekst)
        self.assertIn("50-boek", tekst)
        self.assertIn("Kaarten innemen", tekst)


if __name__ == "__main__":
    unittest.main()
