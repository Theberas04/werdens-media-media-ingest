"""Tests voor groep Q (500-boek 322-340): foutscenario's en herstel."""
from __future__ import annotations

import tempfile
import unittest
from datetime import datetime, timedelta, timezone
from pathlib import Path
from unittest import mock

from opslag import herstel
class TussenstandTest(unittest.TestCase):
    def setUp(self) -> None:
        self.map = Path(tempfile.mkdtemp())

    def test_lees_tussenstand_leest_de_regels(self) -> None:
        pad = self.map / "voortgang.jsonl"
        pad.write_text(
            '{"bestand": "A001.MOV", "doel": "/mnt/A", "bron_bytes": 100, '
            '"gekopieerd": 100, "status": "klaar"}\n'
            '{"bestand": "A002.MOV", "doel": "/mnt/A", "bron_bytes": 100, '
            '"gekopieerd": 40, "status": "bezig"}\n',
            encoding="utf-8",
        )
        uit = herstel.lees_tussenstand(pad)
        self.assertEqual(len(uit["regels"]), 2)
        self.assertEqual(uit["onleesbaar"], 0)
        self.assertFalse(uit["half"])

    def test_lees_tussenstand_verdraagt_een_halve_laatste_regel(self) -> None:
        pad = self.map / "voortgang.jsonl"
        pad.write_text(
            '{"bestand": "A001.MOV", "status": "klaar"}\n'
            '{"bestand": "A002.MOV", "bron_',
            encoding="utf-8",
        )
        uit = herstel.lees_tussenstand(pad)
        self.assertEqual(len(uit["regels"]), 1)
        self.assertEqual(uit["onleesbaar"], 1)
        self.assertTrue(uit["half"])

    def test_lees_tussenstand_zonder_bestand_zegt_dat(self) -> None:
        uit = herstel.lees_tussenstand(self.map / "bestaat-niet.jsonl")
        self.assertEqual(uit["regels"], [])
        self.assertIn("Geen tussenstand", uit["tekst"])


class StroomuitvalTest(unittest.TestCase):
    def test_herstelplan_wijst_het_onbetrouwbare_bestand_aan(self) -> None:
        regels = [
            {"bestand": "A001.MOV", "bron_bytes": 100, "gekopieerd": 100, "status": "klaar"},
            {"bestand": "A002.MOV", "bron_bytes": 100, "gekopieerd": 40, "status": "bezig"},
        ]
        uit = herstel.herstelplan_stroomuitval(regels, verwacht=["A001.MOV", "A002.MOV", "A003.MOV"])
        self.assertEqual(uit["klaar"], ["A001.MOV"])
        self.assertEqual(uit["onbetrouwbaar"], ["A002.MOV"])
        self.assertEqual(uit["hervat_bij"], "A002.MOV")
        self.assertEqual(uit["mogelijk_nog_te_doen"], ["A003.MOV"])
        self.assertIn("A002.MOV", uit["tekst"])

    def test_herstelplan_zonder_bestandslijst_verzint_niets(self) -> None:
        uit = herstel.herstelplan_stroomuitval([
            {"bestand": "A001.MOV", "bron_bytes": 100, "gekopieerd": 100, "status": "klaar"},
        ])
        self.assertTrue(uit["niet_te_controleren"])
        self.assertIn("onbekend", " ".join(uit["niet_te_controleren"]))

    def test_herstelplan_wanneer_alles_klaar_is(self) -> None:
        uit = herstel.herstelplan_stroomuitval([
            {"bestand": "A001.MOV", "bron_bytes": 100, "gekopieerd": 100, "status": "klaar"},
        ], verwacht=["A001.MOV"])
        self.assertIsNone(uit["hervat_bij"])
        self.assertEqual(uit["onbetrouwbaar"], [])


class KaartWegTest(unittest.TestCase):
    def test_kaart_weg_verdeelt_compleet_half_en_ontbrekend(self) -> None:
        verwacht = [{"naam": "A", "bytes": 100}, {"naam": "B", "bytes": 200},
                    {"naam": "C", "bytes": 300}, {"naam": "D", "bytes": 400}]
        aanwezig = [{"naam": "A", "bytes": 100}, {"naam": "B", "bytes": 80}]
        uit = herstel.kaart_weg_herstel(verwacht, aanwezig)
        self.assertEqual(uit["compleet"], ["A"])
        self.assertEqual(uit["half"], ["B"])
        self.assertEqual(uit["ontbreekt"], ["C", "D"])
        self.assertEqual(uit["hervat_bij"], "C")

    def test_kaart_weg_meldt_dat_de_bron_niet_te_controleren_is(self) -> None:
        uit = herstel.kaart_weg_herstel([{"naam": "A", "bytes": 100}], [])
        self.assertFalse(uit["controleerbaar"])
        self.assertIn("niet tegen de bron", uit["niet_te_controleren"])


class SchijfVolTest(unittest.TestCase):
    def test_past_de_ingest_met_ruimte_over(self) -> None:
        uit = herstel.past_de_ingest(1000, 800)
        self.assertTrue(uit["past"])
        self.assertEqual(uit["tekort_bytes"], 0)

    def test_past_de_ingest_met_tekort_en_marge(self) -> None:
        uit = herstel.past_de_ingest(1000, 800, marge_bytes=300)
        self.assertFalse(uit["past"])
        self.assertEqual(uit["tekort_bytes"], 100)
        self.assertIn("tekort", uit["advies"])


class LeesfoutTest(unittest.TestCase):
    def setUp(self) -> None:
        self.map = Path(tempfile.mkdtemp())

    def test_leesfout_herstel_leest_een_schoon_bestand(self) -> None:
        bestand = self.map / "kaart.bin"
        bestand.write_bytes(b"x" * 4096)
        uit = herstel.leesfout_herstel(bestand, blokgrootte=1024)
        self.assertTrue(uit["schoon"])
        self.assertEqual(uit["gelezen_bytes"], 4096)
        self.assertEqual(uit["verloren_bytes"], 0)

    def test_leesfout_herstel_meldt_een_onleesbaar_blok(self) -> None:
        bestand = self.map / "kaart.bin"
        bestand.write_bytes(b"x" * 3072)
        echt_open = Path.open

        def nep_open(self, mode="r", *a, **k):
            if self == bestand and "b" in mode:
                return _HaperendeStroom([b"a" * 1024, b"b" * 1024, b"c" * 1024], faal_bij=1)
            return echt_open(self, mode, *a, **k)

        with mock.patch.object(Path, "open", nep_open):
            uit = herstel.leesfout_herstel(bestand, blokgrootte=1024)
        self.assertFalse(uit["schoon"])
        self.assertEqual(len(uit["fout_blokken"]), 1)
        self.assertEqual(uit["verloren_bytes"], 1024)

    def test_leesfout_herstel_weigert_een_map(self) -> None:
        with self.assertRaises(FileNotFoundError):
            herstel.leesfout_herstel(self.map)


class NetwerkstoringTest(unittest.TestCase):
    def test_netwerkstoring_berekent_de_volgende_wachttijd(self) -> None:
        nu = datetime(2026, 12, 16, 12, 0, tzinfo=timezone.utc)
        uit = herstel.netwerkstoring_plan([
            {"moment": (nu - timedelta(seconds=20)).isoformat(), "gelukt": False},
            {"moment": (nu - timedelta(seconds=10)).isoformat(), "gelukt": False},
        ], nu=nu)
        self.assertEqual(uit["reeks"], 2)
        self.assertEqual(uit["wacht_seconden"], 60.0)
        self.assertFalse(uit["hardnekkig"])

    def test_netwerkstoring_is_hardnekkig_na_lange_uitval(self) -> None:
        nu = datetime(2026, 12, 16, 12, 0, tzinfo=timezone.utc)
        uit = herstel.netwerkstoring_plan([
            {"moment": (nu - timedelta(seconds=900)).isoformat(), "gelukt": False},
        ], nu=nu)
        self.assertTrue(uit["hardnekkig"])
        self.assertIn("lokaal", uit["tekst"])

    def test_netwerkstoring_zonder_storing_na_een_succes(self) -> None:
        nu = datetime(2026, 12, 16, 12, 0, tzinfo=timezone.utc)
        uit = herstel.netwerkstoring_plan([
            {"moment": (nu - timedelta(seconds=60)).isoformat(), "gelukt": False},
            {"moment": (nu - timedelta(seconds=10)).isoformat(), "gelukt": True},
        ], nu=nu)
        self.assertEqual(uit["reeks"], 0)
        self.assertFalse(uit["hardnekkig"])

    def test_netwerkstoring_zonder_pogingen(self) -> None:
        uit = herstel.netwerkstoring_plan([])
        self.assertIsNone(uit["hardnekkig"])
        self.assertIn("Geen pogingen", uit["tekst"])


class CloudUitvalTest(unittest.TestCase):
    def test_clouduitval_past_lokaal(self) -> None:
        uit = herstel.clouduitval_opvang(
            [{"naam": "A", "bytes": 400}, {"naam": "B", "bytes": 400}], 1000)
        self.assertTrue(uit["past_lokaal"])
        self.assertEqual(uit["wacht_bytes"], 800)

    def test_clouduitval_met_tekort(self) -> None:
        uit = herstel.clouduitval_opvang([{"naam": "A", "bytes": 2000}], 1000)
        self.assertFalse(uit["past_lokaal"])
        self.assertEqual(uit["tekort_bytes"], 1000)


class AccountGeblokkeerdTest(unittest.TestCase):
    def test_account_niet_geblokkeerd(self) -> None:
        uit = herstel.account_geblokkeerd({"naam": "sanne"})
        self.assertFalse(uit["geblokkeerd"])
        self.assertIn("niet geblokkeerd", uit["tekst"])

    def test_account_geblokkeerd_met_bekende_eindtijd(self) -> None:
        nu = datetime(2026, 12, 16, 12, 0, tzinfo=timezone.utc)
        uit = herstel.account_geblokkeerd(
            {"naam": "sanne", "geblokkeerd": True, "reden": "te veel aanmeldingen",
             "geblokkeerd_tot": (nu + timedelta(minutes=30)).isoformat()}, nu=nu)
        self.assertTrue(uit["geblokkeerd"])
        self.assertEqual(uit["resterend_seconden"], 1800.0)
        self.assertFalse(uit["duur_onbekend"])

    def test_account_geblokkeerd_zonder_eindtijd_is_onbekend(self) -> None:
        uit = herstel.account_geblokkeerd(
            {"naam": "sanne", "geblokkeerd": True, "offline_doorgaan": True})
        self.assertTrue(uit["duur_onbekend"])
        self.assertIsNone(uit["resterend_seconden"])
        self.assertIn("onbekend", uit["tekst"])

    def test_account_verstreken_eindtijd_is_niet_te_controleren(self) -> None:
        nu = datetime(2026, 12, 16, 12, 0, tzinfo=timezone.utc)
        uit = herstel.account_geblokkeerd(
            {"naam": "sanne", "geblokkeerd": True,
             "geblokkeerd_tot": (nu - timedelta(minutes=5)).isoformat()}, nu=nu)
        self.assertIn("niet te controleren", uit["tekst"])


class BeschadigdeAdministratieTest(unittest.TestCase):
    def setUp(self) -> None:
        self.map = Path(tempfile.mkdtemp())

    def test_beschadigde_administratie_redt_wat_leesbaar_is(self) -> None:
        pad = self.map / "administratie.jsonl"
        pad.write_text(
            '{"kaart": "K1", "status": "klaar"}\n'
            '{dit is geen json}\n'
            '{"kaart": "K3", "status": "klaar"}\n',
            encoding="utf-8",
        )
        uit = herstel.beschadigde_administratie(pad)
        self.assertEqual(uit["aantal_gered"], 2)
        self.assertEqual(uit["aantal_beschadigd"], 1)
        self.assertEqual(uit["beschadigd"][0]["regelnummer"], 2)
        self.assertFalse(uit["alles_gered"])

    def test_beschadigde_administratie_schoon_bestand(self) -> None:
        pad = self.map / "administratie.jsonl"
        pad.write_text('{"kaart": "K1"}\n{"kaart": "K2"}\n', encoding="utf-8")
        uit = herstel.beschadigde_administratie(pad)
        self.assertTrue(uit["alles_gered"])
        self.assertEqual(uit["totaal_regels"], 2)

    def test_beschadigde_administratie_zonder_bestand(self) -> None:
        uit = herstel.beschadigde_administratie(self.map / "weg.jsonl")
        self.assertEqual(uit["totaal_regels"], 0)
        self.assertIn("Geen administratie", uit["tekst"])


class GedeeltelijkeUploadTest(unittest.TestCase):
    def test_gedeeltelijke_upload_verdeelt_de_delen(self) -> None:
        uit = herstel.gedeeltelijke_upload([
            {"deel": 1, "verwacht_bytes": 100, "ontvangen_bytes": 100},
            {"deel": 2, "verwacht_bytes": 100, "ontvangen_bytes": 50},
            {"deel": 3, "verwacht_bytes": 100, "ontvangen_bytes": 0},
        ], totaal_delen=4)
        self.assertEqual(uit["klaar"], [1])
        self.assertEqual(uit["deels"], [2])
        self.assertEqual(uit["leeg"], [3])
        self.assertEqual(uit["ontbreekt"], [4])
        self.assertEqual(uit["nog_bytes"], 150)
        self.assertTrue(uit["nog_bytes_onbekend"])
        self.assertEqual(uit["moeten_opnieuw"], [2, 3, 4])

    def test_gedeeltelijke_upload_als_alles_binnen_is(self) -> None:
        uit = herstel.gedeeltelijke_upload([
            {"deel": 1, "verwacht_bytes": 100, "ontvangen_bytes": 100},
            {"deel": 2, "verwacht_bytes": 100, "ontvangen_bytes": 100},
        ], totaal_delen=2)
        self.assertEqual(uit["moeten_opnieuw"], [])
        self.assertEqual(uit["nog_bytes"], 0)
        self.assertFalse(uit["nog_bytes_onbekend"])


class AntivirusblokkadeTest(unittest.TestCase):
    def setUp(self) -> None:
        self.map = Path(tempfile.mkdtemp())

    def test_antivirus_detecteert_stilstand(self) -> None:
        uit = herstel.antivirusblokkade(self.map / "nergens.bin", metingen=[
            {"moment": "2026-12-16T11:00:00", "bytes": 500},
            {"moment": "2026-12-16T11:01:00", "bytes": 500},
        ], proberen=False)
        self.assertEqual(uit["groei_bytes"], 0)
        self.assertTrue(uit["stilstand"])
        self.assertTrue(uit["geblokkeerd"])
        self.assertIn("stil", uit["tekst"])

    def test_antivirus_ziet_voortgang(self) -> None:
        uit = herstel.antivirusblokkade(self.map / "nergens.bin", metingen=[
            {"moment": "2026-12-16T11:00:00", "bytes": 500},
            {"moment": "2026-12-16T11:01:00", "bytes": 800},
        ], proberen=False)
        self.assertEqual(uit["groei_bytes"], 300)
        self.assertFalse(uit["geblokkeerd"])

    def test_antivirus_proeft_of_het_bestand_bijgeschreven_kan_worden(self) -> None:
        bestand = self.map / "doel.bin"
        bestand.write_bytes(b"x")
        uit = herstel.antivirusblokkade(bestand)
        self.assertFalse(uit["vergrendeld"])
        self.assertFalse(uit["geblokkeerd"])

    def test_antivirus_zonder_aanwijzing_blijft_onbekend(self) -> None:
        uit = herstel.antivirusblokkade(self.map / "nergens.bin", metingen=[], proberen=False)
        self.assertIsNone(uit["geblokkeerd"])
        self.assertIn("Niet vast te stellen", uit["tekst"])


class SchijfLosgeraaktTest(unittest.TestCase):
    def test_schijf_losgeraakt_wijst_de_achterblijver_aan(self) -> None:
        regels = [
            {"bestand": "A001.MOV", "doel": "/mnt/ssdA", "bron_bytes": 100,
             "gekopieerd": 100, "status": "klaar"},
            {"bestand": "A001.MOV", "doel": "/mnt/ssdB", "bron_bytes": 100,
             "gekopieerd": 40, "status": "bezig"},
        ]
        uit = herstel.schijf_losgeraakt_herstel(regels, aanwezige_schijven=["ssdA"])
        self.assertEqual(uit["losgeraakt"], ["/mnt/ssdB"])
        self.assertEqual(uit["per_bestemming"]["/mnt/ssdB"]["aantal_open"], 1)
        self.assertTrue(uit["per_bestemming"]["/mnt/ssdA"]["aangesloten"])

    def test_schijf_losgeraakt_zonder_schijvenlijst_is_onbekend(self) -> None:
        uit = herstel.schijf_losgeraakt_herstel([
            {"bestand": "A001.MOV", "doel": "/mnt/ssdA", "bron_bytes": 100,
             "gekopieerd": 100, "status": "klaar"},
        ])
        self.assertTrue(uit["niet_te_controleren"])
        self.assertIsNone(uit["per_bestemming"]["/mnt/ssdA"]["aangesloten"])


class BeschrijfTest(unittest.TestCase):
    def test_beschrijf_noemt_alle_elf_opties(self) -> None:
        tekst = herstel.beschrijf()
        for nummer, titel, functie in herstel.OPTIES:
            self.assertIn(str(nummer), tekst)
            self.assertIn(functie, tekst)
        self.assertEqual(len(herstel.OPTIES), 11)


# Een stroom die één blok laat haperen, om de leesfout-afhandeling te testen
# zonder een echt kapotte kaart nodig te hebben.
class _HaperendeStroom:
    def __init__(self, blokken: list[bytes], *, faal_bij: int):
        self._blokken = blokken
        self._faal = faal_bij
        self._i = 0

    def read(self, _n: int) -> bytes:
        if self._i == self._faal:
            self._i += 1
            raise OSError("simulatie: blok niet leesbaar")
        if self._i < len(self._blokken):
            blok = self._blokken[self._i]
            self._i += 1
            return blok
        return b""

    def seek(self, pos: int) -> int:
        return pos

    def __enter__(self) -> "_HaperendeStroom":
        return self

    def __exit__(self, *_uitzondering) -> bool:
        return False


if __name__ == "__main__":
    unittest.main()
