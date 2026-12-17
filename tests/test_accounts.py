import json
import tempfile
import unittest
from pathlib import Path

from applicatie.accounts import (
    AUDIT_VIEW,
    INGEST_START,
    ONEDRIVE_CONFIGURE,
    ONEDRIVE_UPLOAD,
    SETTINGS_MANAGE,
    USERS_MANAGE,
    VERIFY_RUN,
    AccountsStore,
    AuthError,
    allowed_views,
    can,
    check_password,
    hash_password,
    role_label,
)


class PasswordTests(unittest.TestCase):
    def test_password_hash_roundtrip_and_rejection(self):
        stored = hash_password("Korrekt-Paard-1")
        self.assertTrue(stored.startswith("pbkdf2_sha256$"))
        self.assertTrue(check_password(stored, "Korrekt-Paard-1"))
        self.assertFalse(check_password(stored, "korrekt-paard-1"))
        self.assertFalse(check_password("onzin", "Korrekt-Paard-1"))

    def test_same_password_gets_a_different_salt_every_time(self):
        first = hash_password("Korrekt-Paard-1")
        second = hash_password("Korrekt-Paard-1")
        self.assertNotEqual(first, second)
        self.assertTrue(check_password(first, "Korrekt-Paard-1"))
        self.assertTrue(check_password(second, "Korrekt-Paard-1"))

    def test_short_password_is_refused(self):
        with self.assertRaises(ValueError):
            hash_password("kort")


class PermissionTests(unittest.TestCase):
    def test_beheerder_may_do_everything(self):
        for capability in (INGEST_START, VERIFY_RUN, ONEDRIVE_UPLOAD, ONEDRIVE_CONFIGURE,
                           SETTINGS_MANAGE, USERS_MANAGE, AUDIT_VIEW):
            self.assertTrue(can("beheerder", capability), capability)

    def test_operator_may_ingest_and_upload_but_not_manage(self):
        self.assertTrue(can("operator", INGEST_START))
        self.assertTrue(can("operator", ONEDRIVE_UPLOAD))
        self.assertFalse(can("operator", USERS_MANAGE))
        self.assertFalse(can("operator", SETTINGS_MANAGE))
        self.assertFalse(can("operator", ONEDRIVE_CONFIGURE))

    def test_controleur_verifies_but_does_not_ingest(self):
        self.assertTrue(can("controleur", VERIFY_RUN))
        self.assertFalse(can("controleur", INGEST_START))
        self.assertFalse(can("controleur", ONEDRIVE_UPLOAD))

    def test_kijker_only_reads_documents(self):
        self.assertEqual(allowed_views("kijker"), ("overview", "koffer", "documents"))
        self.assertEqual(can("kijker", VERIFY_RUN), False)

    def test_beheerder_sees_every_view(self):
        self.assertEqual(len(allowed_views("beheerder")), 9)
        self.assertIn("users", allowed_views("beheerder"))
        self.assertNotIn("users", allowed_views("operator"))

    def test_role_labels_are_dutch(self):
        self.assertEqual(role_label("beheerder"), "Beheerder")
        self.assertEqual(role_label("onbekend"), "onbekend")


class AccountsStoreTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.path = Path(self.tmp.name) / "accounts.json"

    def tearDown(self):
        self.tmp.cleanup()

    def maak(self) -> AccountsStore:
        store = AccountsStore.load(self.path)
        self.admin = store.setup_admin("Tom Werdens", "Beheer-Wachtwoord-1")
        return store

    def test_first_run_needs_setup_and_creates_one_admin(self):
        store = AccountsStore.load(self.path)
        self.assertTrue(store.needs_setup)
        admin = store.setup_admin("Tom Werdens", "Beheer-Wachtwoord-1")
        self.assertEqual(admin["role"], "beheerder")
        self.assertFalse(store.needs_setup)
        with self.assertRaises(PermissionError):
            store.setup_admin("Sluipweg", "Nog-Een-Wachtwoord-1")

    def test_admin_creates_users_and_operator_may_not(self):
        store = self.maak()
        operator = store.create_user("Sanne Camera", "operator", "Operator-Wachtwoord-1", actor=self.admin)
        self.assertEqual(operator["role_label"], "Operator")
        with self.assertRaises(PermissionError):
            store.create_user("Stiekem", "beheerder", "Stiekem-Wachtwoord-1", actor=operator)
        with self.assertRaises(ValueError):
            store.create_user("Sanne Camera", "kijker", "Dubbel-Wachtwoord-1", actor=self.admin)

    def test_authentication_locks_after_five_attempts_and_admin_unlocks(self):
        store = self.maak()
        user = store.create_user("Sanne Camera", "operator", "Operator-Wachtwoord-1", actor=self.admin)
        for poging in range(4):
            with self.assertRaises(AuthError) as ctx:
                store.authenticate(user["id"], "fout")
            self.assertIn(str(4 - poging), str(ctx.exception))
        with self.assertRaises(AuthError):
            store.authenticate(user["id"], "fout")
        self.assertTrue(store.is_locked(user["id"]))
        with self.assertRaises(AuthError):
            store.authenticate(user["id"], "Operator-Wachtwoord-1")
        store.unlock(user["id"], actor=self.admin)
        self.assertFalse(store.is_locked(user["id"]))
        self.assertEqual(store.authenticate(user["id"], "Operator-Wachtwoord-1")["display_name"], "Sanne Camera")

    def test_inactive_account_cannot_sign_in(self):
        store = self.maak()
        user = store.create_user("Sanne Camera", "operator", "Operator-Wachtwoord-1", actor=self.admin)
        store.set_active(user["id"], False, actor=self.admin)
        self.assertEqual([u["id"] for u in store.selectable()], [self.admin["id"]])
        with self.assertRaises(AuthError):
            store.authenticate(user["id"], "Operator-Wachtwoord-1")

    def test_role_change_and_last_admin_protection(self):
        store = self.maak()
        user = store.create_user("Sanne Camera", "operator", "Operator-Wachtwoord-1", actor=self.admin)
        store.set_role(user["id"], "controleur", actor=self.admin)
        self.assertTrue(can(store.find(user["id"])["role"], VERIFY_RUN))
        with self.assertRaises(ValueError):
            store.set_role(self.admin["id"], "kijker", actor=self.admin)

    def test_password_reset_and_own_change(self):
        store = self.maak()
        user = store.create_user("Sanne Camera", "operator", "Operator-Wachtwoord-1", actor=self.admin)
        store.reset_password(user["id"], "Nieuw-Wachtwoord-2", actor=self.admin)
        self.assertTrue(store.find(user["id"])["must_change_password"])
        store.authenticate(user["id"], "Nieuw-Wachtwoord-2")
        with self.assertRaises(AuthError):
            store.change_own_password(user["id"], "verkeerd", "Derde-Wachtwoord-3")
        store.change_own_password(user["id"], "Nieuw-Wachtwoord-2", "Derde-Wachtwoord-3")
        self.assertFalse(store.find(user["id"])["must_change_password"])
        store.authenticate(user["id"], "Derde-Wachtwoord-3")

    def test_audit_log_records_actions_and_refusals(self):
        store = self.maak()
        user = store.create_user("Sanne Camera", "operator", "Operator-Wachtwoord-1", actor=self.admin)
        with self.assertRaises(PermissionError):
            store.create_user("Stiekem", "kijker", "Stiekem-Wachtwoord-1", actor=user)
        with self.assertRaises(AuthError):
            store.authenticate(user["id"], "fout")
        actions = [(row["action"], row["result"]) for row in store.audit_log()]
        self.assertIn(("gebruiker aanmaken", "geweigerd"), actions)
        self.assertIn(("aanmelden", "onjuist wachtwoord"), actions)
        self.assertTrue(all(row["actor"] for row in store.audit_log()))

    def test_store_persists_users_and_never_writes_plain_passwords(self):
        store = self.maak()
        store.create_user("Sanne Camera", "operator", "Operator-Wachtwoord-1", actor=self.admin)
        store.save()
        raw = self.path.read_text(encoding="utf-8")
        self.assertNotIn("Operator-Wachtwoord-1", raw)
        self.assertNotIn("Beheer-Wachtwoord-1", raw)
        heropend = AccountsStore.load(self.path)
        self.assertEqual(len(heropend.users()), 2)
        self.assertEqual(heropend.authenticate(self.admin["id"], "Beheer-Wachtwoord-1")["role"], "beheerder")

    def test_save_is_atomic_and_leaves_no_temp_file(self):
        store = self.maak()
        store.save()
        self.assertFalse((self.path.parent / "accounts.tmp").exists())
        self.assertEqual(json.loads(self.path.read_text(encoding="utf-8"))["version"], 1)

    def test_data_dir_can_be_redirected(self):
        from applicatie.accounts import app_data_dir

        self.assertEqual(app_data_dir({"WERDENS_MEDIA_DATA_DIR": str(self.tmp.name)}), Path(self.tmp.name))


if __name__ == "__main__":
    unittest.main()
