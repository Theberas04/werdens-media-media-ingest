"""Tests voor meldingen bij aanmelden en bij een geweigerde handeling."""
from __future__ import annotations

import json
import tempfile
import unittest
from pathlib import Path

from applicatie.app_settings import SettingsStore
from applicatie.notifications import Melder, machine_naam


class FakeAntwoord:
    def __init__(self, lichaam: str = "ok", status: int = 200):
        self.status = status
        self._lichaam = lichaam.encode("utf-8")

    def read(self) -> bytes:
        return self._lichaam

    def __enter__(self):
        return self

    def __exit__(self, *_):
        return False


class Opvanger:
    """Onthoudt wat er verstuurd zou zijn."""

    def __init__(self, lichaam: str = "ok"):
        self.verzoeken: list[tuple[str, bytes | None]] = []
        self.lichaam = lichaam

    def __call__(self, verzoek, timeout=None):
        self.verzoeken.append((verzoek.full_url, verzoek.data))
        return FakeAntwoord(self.lichaam)


def melder_met(tmp: str, **instellingen) -> tuple[Melder, Opvanger]:
    store = SettingsStore.load(Path(tmp) / "settings.json")
    store.update(notify_method="webhook", notify_webhook_url="http://voorbeeld.test/melding")
    if instellingen:
        store.update(**instellingen)
    opvanger = Opvanger()
    return Melder(store, opener=opvanger), opvanger


class AanmeldingMeldenTests(unittest.TestCase):
    def test_mislukte_aanmelding_gaat_altijd_naar_buiten(self):
        with tempfile.TemporaryDirectory() as tmp:
            melder, opvanger = melder_met(tmp)
            uitkomst = melder.meld_aanmelding(naam="Sanne", rol="Operator", gelukt=False,
                                              reden="Onjuist wachtwoord. Nog 4 poging(en).",
                                              machine="montage-01")
            self.assertTrue(uitkomst["verstuurd"])
            self.assertEqual(len(opvanger.verzoeken), 1)
            tekst = opvanger.verzoeken[0][1].decode("utf-8")
            self.assertIn("Mislukte aanmelding: Sanne", tekst)
            self.assertIn("Onjuist wachtwoord", tekst)
            self.assertIn("montage-01", tekst)

    def test_geslaagde_aanmelding_zwijgt_tenzij_aangezet(self):
        with tempfile.TemporaryDirectory() as tmp:
            melder, opvanger = melder_met(tmp)
            uitkomst = melder.meld_aanmelding(naam="Tom", rol="Beheerder", gelukt=True)
            self.assertFalse(uitkomst["verstuurd"])
            self.assertEqual(opvanger.verzoeken, [])

    def test_geslaagde_aanmelding_als_het_is_aangezet(self):
        with tempfile.TemporaryDirectory() as tmp:
            melder, opvanger = melder_met(tmp, notify_on_signin=True)
            uitkomst = melder.meld_aanmelding(naam="Tom", rol="Beheerder", gelukt=True)
            self.assertTrue(uitkomst["verstuurd"])
            self.assertIn("Aanmelding: Tom", opvanger.verzoeken[0][1].decode("utf-8"))

    def test_zonder_kanaal_wordt_niets_verstuurd_maar_wel_gemeld(self):
        with tempfile.TemporaryDirectory() as tmp:
            store = SettingsStore.load(Path(tmp) / "settings.json")
            melder = Melder(store, opener=Opvanger())
            uitkomst = melder.meld_aanmelding(naam="Tom", rol="Beheerder", gelukt=False, reden="x")
            self.assertFalse(uitkomst["verstuurd"])
            self.assertIn("uit", uitkomst["kanaal"])


class GeweigerdeHandelingTests(unittest.TestCase):
    def test_geweigerde_handeling_wordt_gemeld(self):
        with tempfile.TemporaryDirectory() as tmp:
            melder, opvanger = melder_met(tmp)
            uitkomst = melder.meld_geweigerde_handeling(naam="Sanne", rol="Operator",
                                                        handeling="wachtwoord opnieuw instellen",
                                                        machine="montage-01")
            self.assertTrue(uitkomst["verstuurd"])
            tekst = opvanger.verzoeken[0][1].decode("utf-8")
            self.assertIn("Geweigerde handeling: Sanne", tekst)
            self.assertIn("wachtwoord opnieuw instellen", tekst)

    def test_geweigerde_handeling_is_uit_te_zetten(self):
        with tempfile.TemporaryDirectory() as tmp:
            melder, opvanger = melder_met(tmp, notify_on_denied=False)
            uitkomst = melder.meld_geweigerde_handeling(naam="Sanne", rol="Operator", handeling="x")
            self.assertFalse(uitkomst["verstuurd"])
            self.assertEqual(opvanger.verzoeken, [])

    def test_machine_naam_is_nooit_leeg(self):
        self.assertTrue(machine_naam().strip())


class InstellingenTests(unittest.TestCase):
    def test_nieuwe_schakelaars_staan_in_de_standaardinstellingen(self):
        with tempfile.TemporaryDirectory() as tmp:
            store = SettingsStore.load(Path(tmp) / "settings.json")
            self.assertFalse(store.get("notify_on_signin"), "aanmelden melden staat standaard uit")
            self.assertTrue(store.get("notify_on_denied"), "geweigerde handeling melden staat aan")
            store.update(notify_on_signin=True)
            self.assertTrue(json.loads((Path(tmp) / "settings.json").read_text(encoding="utf-8"))
                            ["notify_on_signin"])


if __name__ == "__main__":
    unittest.main()
