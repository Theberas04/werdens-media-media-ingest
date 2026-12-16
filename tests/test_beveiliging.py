"""Tests voor het wachtwoordbeleid, het verzegelde logboek en de reservebeheerder."""
from __future__ import annotations

import json
import tempfile
import unittest
from datetime import datetime, timedelta, timezone
from pathlib import Path

from applicatie.accounts import (WACHTWOORD_HERGEBRUIK, AccountsStore, check_password,
                      hash_password, wachtwoord_verlopen)

WACHTWOORD = "Korrekt-Paard-1"
ANDER = "Ander-Wachtwoord-9"


def nieuwe_store(tmp: str) -> AccountsStore:
    store = AccountsStore.load(Path(tmp) / "accounts.json")
    store.setup_admin("Tom Werdens", WACHTWOORD)
    return store


class WachtwoordbeleidTests(unittest.TestCase):
    def test_nieuw_account_krijgt_een_wijzigdatum(self):
        with tempfile.TemporaryDirectory() as tmp:
            store = nieuwe_store(tmp)
            beheerder = store.users()[0]
            self.assertTrue(beheerder["password_changed_at"])
            self.assertEqual(beheerder["password_history"], [])
            self.assertFalse(store.public(beheerder)["password_expired"])

    def test_hergebruik_van_hetzelfde_wachtwoord_wordt_geweigerd(self):
        with tempfile.TemporaryDirectory() as tmp:
            store = nieuwe_store(tmp)
            beheerder = store.users()[0]
            sleutel = {"display_name": "Tom Werdens", "role": "beheerder", "id": beheerder["id"]}
            with self.assertRaises(ValueError):
                store.change_own_password(beheerder["id"], WACHTWOORD, WACHTWOORD)
            store.change_own_password(beheerder["id"], WACHTWOORD, ANDER)
            with self.assertRaises(ValueError):
                store.change_own_password(beheerder["id"], ANDER, WACHTWOORD)
            store.change_own_password(beheerder["id"], ANDER, "Derde-Wachtwoord-3")
            self.assertTrue(check_password(store.find(beheerder["id"])["password"], "Derde-Wachtwoord-3"))
            self.assertTrue(sleutel)

    def test_geschiedenis_bewaart_minstens_de_laatste_wachtwoorden(self):
        with tempfile.TemporaryDirectory() as tmp:
            store = nieuwe_store(tmp)
            beheerder = store.users()[0]
            wachtwoorden = [WACHTWOORD] + [f"Tussenstap-{nummer}-x" for nummer in range(1, 8)]
            huidig = wachtwoorden[0]
            for volgend in wachtwoorden[1:]:
                store.change_own_password(beheerder["id"], huidig, volgend)
                huidig = volgend
            geschiedenis = store.find(beheerder["id"])["password_history"]
            self.assertEqual(len(geschiedenis), WACHTWOORD_HERGEBRUIK)
            # Het oudste bewaarde wachtwoord mag niet meer gekozen worden.
            self.assertTrue(any(check_password(item, wachtwoorden[-2]) for item in geschiedenis))

    def test_personeelsbeheerder_mag_geen_oud_wachtwoord_terugzetten(self):
        with tempfile.TemporaryDirectory() as tmp:
            store = nieuwe_store(tmp)
            beheerder = store.users()[0]
            actor = {"display_name": "Tom Werdens", "role": "beheerder", "id": beheerder["id"]}
            store.reset_password(beheerder["id"], "Eerste-Reserve-1", actor=actor)
            with self.assertRaises(ValueError):
                store.reset_password(beheerder["id"], "Eerste-Reserve-1", actor=actor)
            # Met forceer mag het wel: dat is de weg terug als iemand klem zit.
            store.reset_password(beheerder["id"], "Eerste-Reserve-1", actor=actor, forceer=True)
            self.assertTrue(check_password(store.find(beheerder["id"])["password"], "Eerste-Reserve-1"))

    def test_verlopen_wachtwoord_wordt_gemeld(self):
        oud = {"password_changed_at": (datetime.now(timezone.utc) - timedelta(days=400)).isoformat()}
        vers = {"password_changed_at": datetime.now(timezone.utc).isoformat()}
        self.assertTrue(wachtwoord_verlopen(oud))
        self.assertFalse(wachtwoord_verlopen(vers))
        self.assertFalse(wachtwoord_verlopen({}))
        self.assertFalse(wachtwoord_verlopen(oud, max_dagen=0))

    def test_aanmelden_met_verlopen_wachtwoord_staat_in_het_logboek(self):
        with tempfile.TemporaryDirectory() as tmp:
            store = nieuwe_store(tmp)
            beheerder = store.users()[0]
            beheerder["password_changed_at"] = (
                datetime.now(timezone.utc) - timedelta(days=400)).isoformat(timespec="seconds")
            store.authenticate(beheerder["id"], WACHTWOORD)
            self.assertTrue(any("verlopen" in regel["result"] for regel in store.audit_log()))


class VerzegelingTests(unittest.TestCase):
    def test_ketting_van_zegels_klopt(self):
        with tempfile.TemporaryDirectory() as tmp:
            store = nieuwe_store(tmp)
            uitslag = store.controleer_verzegeling()
            self.assertTrue(uitslag["ok"])
            self.assertEqual(uitslag["ongezegeld"], 0)
            self.assertEqual(uitslag["verzegeld"], uitslag["aantal"])
            self.assertTrue(uitslag["laatste"])

    def test_aangepaste_regel_wordt_gevonden(self):
        with tempfile.TemporaryDirectory() as tmp:
            store = nieuwe_store(tmp)
            store.data["audit"][0]["target"] = "iets anders"
            uitslag = store.controleer_verzegeling()
            self.assertFalse(uitslag["ok"])
            self.assertEqual(uitslag["regel"], 1)
            self.assertIn("gewijzigd", uitslag["reden"])

    def test_weggehaalde_regel_wordt_gevonden(self):
        with tempfile.TemporaryDirectory() as tmp:
            store = nieuwe_store(tmp)
            store.create_user("Sanne", "operator", ANDER, actor=store.users()[0])
            del store.data["audit"][0]
            uitslag = store.controleer_verzegeling()
            self.assertFalse(uitslag["ok"])
            self.assertEqual(uitslag["regel"], 1)

    def test_regels_van_voor_deze_versie_worden_geteld_niet_vervalst_verklaard(self):
        with tempfile.TemporaryDirectory() as tmp:
            pad = Path(tmp) / "accounts.json"
            pad.write_text(json.dumps({"version": 1, "users": [], "audit": [
                {"utc": "2026-01-01T09:00:00+00:00", "actor": "Tom", "action": "aanmelden",
                 "target": "", "result": "ok"}]}), encoding="utf-8")
            store = AccountsStore.load(pad)
            store.setup_admin("Tom Werdens", WACHTWOORD)
            uitslag = store.controleer_verzegeling()
            self.assertTrue(uitslag["ok"])
            self.assertEqual(uitslag["ongezegeld"], 1)
            self.assertEqual(uitslag["aantal"], 2)


class ReservebeheerderTests(unittest.TestCase):
    def _twee_beheerders(self, store: AccountsStore) -> tuple[dict, dict]:
        eerste = store.users()[0]
        tweede = store.create_user("Sanne", "beheerder", ANDER, actor=eerste)
        return eerste, store.find(tweede["id"])

    def test_reserve_aanwijzen_en_vragen(self):
        with tempfile.TemporaryDirectory() as tmp:
            store = nieuwe_store(tmp)
            tom, sanne = self._twee_beheerders(store)
            store.wijs_reserve_aan(sanne["id"], actor=tom)
            self.assertEqual(store.reserve_beheerder()["id"], sanne["id"])
            self.assertTrue(store.public(sanne)["reserve"])
            self.assertFalse(store.public(tom)["reserve"])

    def test_er_is_maar_een_reserve(self):
        with tempfile.TemporaryDirectory() as tmp:
            store = nieuwe_store(tmp)
            tom, sanne = self._twee_beheerders(store)
            store.wijs_reserve_aan(sanne["id"], actor=tom)
            store.wijs_reserve_aan(tom["id"], actor=tom)
            self.assertEqual(store.reserve_beheerder()["id"], tom["id"])
            self.assertFalse(store.public(sanne)["reserve"])

    def test_reserve_moet_beheerder_zijn(self):
        with tempfile.TemporaryDirectory() as tmp:
            store = nieuwe_store(tmp)
            tom = store.users()[0]
            operator = store.create_user("Kijker", "operator", ANDER, actor=tom)
            with self.assertRaises(ValueError):
                store.wijs_reserve_aan(operator["id"], actor=tom)

    def test_reserve_wordt_beschermd(self):
        with tempfile.TemporaryDirectory() as tmp:
            store = nieuwe_store(tmp)
            tom, sanne = self._twee_beheerders(store)
            store.wijs_reserve_aan(sanne["id"], actor=tom)
            with self.assertRaises(ValueError):
                store.delete_user(sanne["id"], actor=tom)
            with self.assertRaises(ValueError):
                store.set_active(sanne["id"], False, actor=tom)
            store.haal_reserve_weg(actor=tom)
            self.assertIsNone(store.reserve_beheerder())
            store.delete_user(sanne["id"], actor=tom)
            self.assertEqual(len(store.users()), 1)


if __name__ == "__main__":
    unittest.main()
