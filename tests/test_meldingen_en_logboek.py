"""Tests voor het doorzoekbare logboek, de meldingen en het weekoverzicht."""
from __future__ import annotations

import json
import tempfile
import unittest
from datetime import datetime, timedelta, timezone
from pathlib import Path

from applicatie.accounts import AccountsStore
from applicatie.history import bewaar_ingest, lees_geschiedenis, week_samenvatting
from applicatie.notifications import CHEAPCONNECT_URL, Melder, samenvatting_tekst, stuur_sms, stuur_webhook


class NepAntwoord:
    """Doet zich voor als het antwoord van urlopen."""

    def __init__(self, status: int, lichaam: str):
        self.status = status
        self._lichaam = lichaam.encode("utf-8")

    def read(self) -> bytes:
        return self._lichaam

    def __enter__(self):
        return self

    def __exit__(self, *_uitzondering):
        return False


def opener_met(status: int, lichaam: str, *, vastgelegd: list | None = None):
    def opener(verzoek, timeout=None):
        if vastgelegd is not None:
            vastgelegd.append(verzoek)
        return NepAntwoord(status, lichaam)

    return opener


class LogboekFilterTests(unittest.TestCase):
    def _store(self, tmp: str) -> AccountsStore:
        store = AccountsStore.load(Path(tmp) / "accounts.json")
        store._log("Tom Werdens", "ingest", "CAM-A-001", "ok")
        store._log("Sanne", "ingest", "CAM-B-002", "ok")
        store._log("Tom Werdens", "controle", "CAM-B-002", "afwijking")
        return store

    def test_filter_op_gebruiker(self):
        with tempfile.TemporaryDirectory() as tmp:
            store = self._store(tmp)
            regels = store.audit_filtered(actor="tom")
            self.assertEqual(len(regels), 2)
            self.assertTrue(all("Tom" in regel["actor"] for regel in regels))

    def test_filter_op_kaart_en_actie(self):
        with tempfile.TemporaryDirectory() as tmp:
            store = self._store(tmp)
            self.assertEqual(len(store.audit_filtered(target="CAM-B-002")), 2)
            self.assertEqual(len(store.audit_filtered(action="controle")), 1)

    def test_filter_op_datum(self):
        with tempfile.TemporaryDirectory() as tmp:
            store = self._store(tmp)
            vandaag = datetime.now(timezone.utc).date().isoformat()
            morgen = (datetime.now(timezone.utc) + timedelta(days=1)).date().isoformat()
            self.assertEqual(len(store.audit_filtered(vanaf=vandaag)), 3)
            self.assertEqual(len(store.audit_filtered(vanaf=morgen)), 0)
            self.assertEqual(len(store.audit_filtered(tot=morgen)), 3)

    def test_limit_geeft_de_laatste_regels(self):
        with tempfile.TemporaryDirectory() as tmp:
            store = self._store(tmp)
            regels = store.audit_filtered(limit=1)
            self.assertEqual(len(regels), 1)
            self.assertEqual(regels[0]["action"], "controle")


class MeldingenTests(unittest.TestCase):
    def test_sms_gebruikt_het_echte_cheapconnect_adres_en_velden(self):
        vastgelegd: list = []
        uitkomst = stuur_sms("Controle mislukt", api_key="SLEUTEL-123", afzender="Werdens",
                             ontvanger="+31612345678",
                             opener=opener_met(200, '{"status":"ok"}', vastgelegd=vastgelegd))
        self.assertTrue(uitkomst["verstuurd"])
        verzoek = vastgelegd[0]
        self.assertEqual(verzoek.full_url, CHEAPCONNECT_URL)
        self.assertEqual(verzoek.get_method(), "POST")
        lichaam = verzoek.data.decode("utf-8")
        for deel in ("apikey=SLEUTEL-123", "from=Werdens", "to=%2B31612345678", "msg=Controle+mislukt"):
            self.assertIn(deel, lichaam)

    def test_sms_meldt_een_foutcode_uit_het_antwoord(self):
        uitkomst = stuur_sms("Test", api_key="k", afzender="a", ontvanger="b",
                             opener=opener_met(200, '{"error":"12: onvoldoende saldo"}'))
        self.assertFalse(uitkomst["verstuurd"])
        self.assertIn("onvoldoende saldo", uitkomst["fout"])

    def test_sms_ziet_een_nulcode_als_gelukt(self):
        uitkomst = stuur_sms("Test", api_key="k", afzender="a", ontvanger="b",
                             opener=opener_met(200, '{"error":"0: verzonden"}'))
        self.assertTrue(uitkomst["verstuurd"])

    def test_sms_zonder_instellingen_verstuurt_niets(self):
        uitkomst = stuur_sms("Test", api_key="", afzender="", ontvanger="")
        self.assertFalse(uitkomst["verstuurd"])
        self.assertIn("niet ingesteld", uitkomst["fout"])

    def test_sms_meldt_http_fout(self):
        uitkomst = stuur_sms("Test", api_key="k", afzender="a", ontvanger="b",
                             opener=opener_met(500, "kapot"))
        self.assertFalse(uitkomst["verstuurd"])
        self.assertIn("HTTP 500", uitkomst["fout"])

    def test_webhook_verstuurt_de_tekst(self):
        vastgelegd: list = []
        uitkomst = stuur_webhook("https://voorbeeld.invalid/melding", "Controle mislukt",
                                 opener=opener_met(200, "ok", vastgelegd=vastgelegd))
        self.assertTrue(uitkomst["verstuurd"])
        self.assertEqual(vastgelegd[0].data.decode("utf-8"), "Controle mislukt")

    def test_webhook_geeft_een_fout_terug(self):
        uitkomst = stuur_webhook("https://voorbeeld.invalid/melding", "Test",
                                 opener=opener_met(404, "niet gevonden"))
        self.assertFalse(uitkomst["verstuurd"])
        self.assertIn("HTTP 404", uitkomst["fout"])

    def test_melder_met_webhook_uit_de_instellingen(self):
        class NepInstellingen:
            def __init__(self, waarden):
                self.waarden = waarden

            def get(self, sleutel):
                return self.waarden.get(sleutel, "")

        vastgelegd: list = []
        melder = Melder(NepInstellingen({"notify_method": "webhook",
                                         "notify_webhook_url": "https://voorbeeld.invalid/m"}),
                        opener=opener_met(200, "ok", vastgelegd=vastgelegd))
        self.assertTrue(melder.actief())
        uitkomst = melder.meld_mislukte_controle(kaart="CAM-A-001", productie="Bruiloft",
                                                 details="Ontbreekt: 1.")
        self.assertTrue(uitkomst["verstuurd"])
        self.assertIn("Mislukte controle: kaart CAM-A-001", vastgelegd[0].data.decode("utf-8"))

    def test_melder_uit_meldt_niets(self):
        class NepInstellingen:
            def get(self, sleutel):
                return "uit" if sleutel == "notify_method" else ""

        melder = Melder(NepInstellingen())
        self.assertFalse(melder.actief())
        uitkomst = melder.meld_mislukte_controle(kaart="CAM-A-001", productie="B", details="")
        self.assertFalse(uitkomst["verstuurd"])
        self.assertIn("staan uit", uitkomst["fout"])


class WeekoverzichtTests(unittest.TestCase):
    def _bewaar(self, pad: Path, *, utc: str, kaart: str, bytes_: int, status: str = "verified",
                productie: str = "Bruiloft"):
        resultaat = {
            "status": status, "card_id": kaart, "shoot": productie, "file_count": 10,
            "bytes": bytes_, "failed_files": [], "destinations": ["a", "b"],
            "manifest": {"created_utc": utc, "card_id": kaart, "shoot": productie},
        }
        bewaar_ingest(resultaat, pad)
        return resultaat

    def test_geschiedenis_bewaren_en_lezen(self):
        with tempfile.TemporaryDirectory() as tmp:
            pad = Path(tmp) / "historie.jsonl"
            self._bewaar(pad, utc="2026-12-15T09:00:00+00:00", kaart="CAM-A-001", bytes_=10 ** 12)
            self._bewaar(pad, utc="2026-12-15T12:00:00+00:00", kaart="CAM-A-002",
                         bytes_=10 ** 12, status="partial")
            self.assertEqual(len(lees_geschiedenis(pad)), 2)
            overzicht = week_samenvatting(pad, nu=datetime(2026, 12, 15, 18, tzinfo=timezone.utc))
            self.assertEqual(overzicht["cards"], 2)
            self.assertEqual(overzicht["files"], 20)
            self.assertAlmostEqual(overzicht["terabytes"], 2 * 10 ** 12 / 1024 ** 4, places=3)
            self.assertEqual(overzicht["failed_ingests"], 1)
            self.assertEqual(overzicht["ingests"], 2)
            self.assertIn("Bruiloft", overzicht["productions"])

    def test_oude_regels_vallen_buiten_de_periode(self):
        with tempfile.TemporaryDirectory() as tmp:
            pad = Path(tmp) / "historie.jsonl"
            self._bewaar(pad, utc="2026-11-01T09:00:00+00:00", kaart="CAM-OUD", bytes_=10 ** 12)
            self._bewaar(pad, utc="2026-12-15T09:00:00+00:00", kaart="CAM-NIEUW", bytes_=10 ** 11)
            overzicht = week_samenvatting(pad, nu=datetime(2026, 12, 15, 18, tzinfo=timezone.utc))
            self.assertEqual(overzicht["card_ids"], ["CAM-NIEUW"])

    def test_mislukte_uploads_tellen_alleen_binnen_de_periode(self):
        with tempfile.TemporaryDirectory() as tmp:
            pad = Path(tmp) / "historie.jsonl"
            self._bewaar(pad, utc="2026-12-15T09:00:00+00:00", kaart="CAM-A-001", bytes_=10 ** 11)
            uploads = [
                {"status": "mislukt", "updated_utc": "2026-12-15T10:00:00+00:00"},
                {"status": "voltooid", "updated_utc": "2026-12-15T10:30:00+00:00"},
                {"status": "mislukt", "updated_utc": "2026-11-01T10:00:00+00:00"},
            ]
            overzicht = week_samenvatting(pad, nu=datetime(2026, 12, 15, 18, tzinfo=timezone.utc),
                                          uploads=uploads)
            self.assertEqual(overzicht["failed_uploads"], 1)

    def test_onleesbare_regels_worden_overgeslagen(self):
        with tempfile.TemporaryDirectory() as tmp:
            pad = Path(tmp) / "historie.jsonl"
            self._bewaar(pad, utc="2026-12-15T09:00:00+00:00", kaart="CAM-A-001", bytes_=10 ** 11)
            with pad.open("a", encoding="utf-8") as bestand:
                bestand.write("{dit is geen json}\n")
            self.assertEqual(len(lees_geschiedenis(pad)), 1)

    def test_samenvattingstekst_is_kort_en_leesbaar(self):
        tekst = samenvatting_tekst({"cards": 3, "files": 1200, "terabytes": 4.25,
                                    "failed_ingests": 1, "failed_uploads": 2})
        self.assertIn("Kaarten: 3", tekst)
        self.assertIn("4.25 TB", tekst)
        self.assertIn("Mislukte uploads: 2", tekst)
        self.assertLess(len(tekst), 200)


if __name__ == "__main__":
    unittest.main()
