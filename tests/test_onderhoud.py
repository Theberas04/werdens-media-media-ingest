"""Tests voor groep P (500-boek 301-320): onderhoud en levensduur."""
from __future__ import annotations

import tempfile
import unittest
from datetime import date, datetime
from pathlib import Path

from werkspoor import onderhoud
from werkspoor.onderhoud import Onderhoudslog


class TellenTest(unittest.TestCase):
    def test_urenteller_rekent_de_rest_uit(self) -> None:
        uit = onderhoud.urenteller({"hours": 1000})
        self.assertEqual(uit["uren"], 1000)
        self.assertEqual(uit["resterend"], onderhoud.UREN_GRENS - 1000)
        self.assertIn("dagen", uit["tekst"])

    def test_urenteller_over_de_grens_zegt_vervangen(self) -> None:
        uit = onderhoud.urenteller({"hours": onderhoud.UREN_GRENS + 1})
        self.assertIn("vervangen", uit["tekst"])

    def test_urenteller_zonder_cijfer_verzint_niets(self) -> None:
        uit = onderhoud.urenteller({})
        self.assertIsNone(uit["uren"])
        self.assertIn("niet te zeggen", uit["tekst"])

    def test_temperatuur_te_warm(self) -> None:
        self.assertTrue(onderhoud.temperatuur({"temp": 70})["te_warm"])
        self.assertFalse(onderhoud.temperatuur({"temp": 40})["te_warm"])
        self.assertIsNone(onderhoud.temperatuur({})["celsius"])

    def test_schrijfvolume_telt_per_schijf(self) -> None:
        uit = onderhoud.schrijfvolume([
            {"schijf": "SSD-A", "bytes": 1000, "datum": "2026-12-01"},
            {"schijf": "SSD-A", "bytes": 500, "datum": "2026-12-02"},
            {"schijf": "SSD-B", "bytes": 250, "datum": "2026-12-02"},
        ])
        self.assertEqual(uit["per_schijf"]["SSD-A"]["bytes"], 1500)
        self.assertEqual(uit["totaal_bytes"], 1750)

    def test_schrijfvolume_kan_vanaf_een_datum(self) -> None:
        uit = onderhoud.schrijfvolume([
            {"schijf": "A", "bytes": 1000, "datum": "2026-01-01"},
            {"schijf": "A", "bytes": 500, "datum": "2026-12-02"},
        ], sinds="2026-06-01")
        self.assertEqual(uit["totaal_bytes"], 500)

    def test_schrijfvolume_gebruikt_doel_als_er_geen_schijf_is(self) -> None:
        uit = onderhoud.schrijfvolume([{"doel": "/mnt/ssd1", "bytes": 10}])
        self.assertIn("/mnt/ssd1", uit["per_schijf"])


class MeetTest(unittest.TestCase):
    def setUp(self) -> None:
        self.map = Path(tempfile.mkdtemp())

    def test_schijftest_schrijft_leest_en_ruimt_op(self) -> None:
        uit = onderhoud.schijftest(self.map, grootte_bytes=2 * 1024 * 1024)
        self.assertEqual(uit["bytes"], 2 * 1024 * 1024)
        self.assertGreater(uit["schrijven_mbps"], 0)
        self.assertGreater(uit["lezen_mbps"], 0)
        self.assertTrue(uit["opgeruimd"])
        self.assertEqual(list(self.map.iterdir()), [])

    def test_schijftest_weigert_een_map_die_niet_bestaat(self) -> None:
        with self.assertRaises(NotADirectoryError):
            onderhoud.schijftest(self.map / "bestaat-niet")

    def test_schrijfsnelheid_meet_en_laat_niets_achter(self) -> None:
        uit = onderhoud.schrijfsnelheid(self.map, grootte_bytes=1024 * 1024)
        self.assertEqual(uit["bytes"], 1024 * 1024)
        self.assertGreater(uit["mbps"], 0)
        self.assertEqual(list(self.map.iterdir()), [])

    def test_leessnelheid_meet_een_bestaand_bestand(self) -> None:
        bestand = self.map / "stuk.bin"
        bestand.write_bytes(b"\0" * (2 * 1024 * 1024))
        uit = onderhoud.leessnelheid(bestand)
        self.assertEqual(uit["bytes"], 2 * 1024 * 1024)
        self.assertGreater(uit["mbps"], 0)

    def test_leessnelheid_weigert_een_map(self) -> None:
        with self.assertRaises(FileNotFoundError):
            onderhoud.leessnelheid(self.map)

    def test_kabeltest_wijst_de_trage_kabel_aan(self) -> None:
        uit = onderhoud.kabeltest([
            {"kabel": "goed", "mbps": 100}, {"kabel": "goed", "mbps": 98},
            {"kabel": "traag", "mbps": 20}, {"kabel": "traag", "mbps": 22},
        ])
        self.assertEqual(uit["verdacht"], ["traag"])
        self.assertIn("traag", uit["tekst"])

    def test_kabeltest_zonder_metingen_zegt_dat(self) -> None:
        self.assertIn("Geen metingen", onderhoud.kabeltest([])["tekst"])


class VastleggenTest(unittest.TestCase):
    def setUp(self) -> None:
        self.map = Path(tempfile.mkdtemp())

    def test_firmwareversie_leest_het_echte_bestand(self) -> None:
        (self.map / "sda" / "device").mkdir(parents=True)
        (self.map / "sda" / "device" / "firmware_rev").write_text("1.2.3\n", encoding="utf-8")
        uit = onderhoud.firmwareversie("sda", wortel=self.map)
        self.assertEqual(uit["firmware"], "1.2.3")

    def test_firmwareversie_zonder_bestand_verzint_niets(self) -> None:
        uit = onderhoud.firmwareversie("sdz", wortel=self.map)
        self.assertIsNone(uit["firmware"])
        self.assertIn("Geen firmwareversie", uit["tekst"])

    def test_firmware_update_zonder_laatste_versie_zegt_dat_het_niet_kan(self) -> None:
        uit = onderhoud.firmware_update({"schijf": "sda", "firmware": "1.0"}, None)
        self.assertIsNone(uit["nieuwer"])
        self.assertIn("laatste versie op", uit["tekst"])

    def test_firmware_update_ziet_een_verschil(self) -> None:
        uit = onderhoud.firmware_update({"schijf": "sda", "firmware": "1.0"}, "2.0",
                                        bron="fabrikant.nl/sda")
        self.assertTrue(uit["nieuwer"])
        self.assertIn("fabrikant.nl/sda", uit["bron"])
        bij = onderhoud.firmware_update({"schijf": "sda", "firmware": "2.0"}, "2.0")
        self.assertFalse(bij["nieuwer"])

    def test_terugroloptie_benoemt_wat_er_anders_is(self) -> None:
        uit = onderhoud.terugroloptie({"firmware": "2.0", "kleur": "blauw"},
                                      {"firmware": "1.0", "kleur": "blauw"})
        self.assertEqual(uit["gewijzigd"], ["firmware"])
        self.assertTrue(uit["terugrolbaar"])
        niets = onderhoud.terugroloptie({"a": 1}, {"a": 1})
        self.assertFalse(niets["terugrolbaar"])

    def test_onderhoudslog_schrijft_en_leest_terug(self) -> None:
        log = Onderhoudslog(self.map / "log.jsonl")
        log.noteer(wat="kabel vernieuwd", wie="Tom",
                   nu=datetime(2026, 12, 14, 9, 0), opmerking="usb-c")
        log.noteer(wat="stof gezogen", wie="Sanne", nu=datetime(2026, 12, 15, 9, 0))
        regels = log.regels()
        self.assertEqual(len(regels), 2)
        self.assertEqual(regels[0]["wie"], "Tom")
        self.assertEqual(regels[1]["wat"], "stof gezogen")

    def test_een_half_geschreven_regel_maakt_de_rest_niet_onleesbaar(self) -> None:
        pad = self.map / "log.jsonl"
        log = Onderhoudslog(pad)
        log.noteer(wat="eerste", wie="Tom", nu=datetime(2026, 12, 14, 9, 0))
        with pad.open("a", encoding="utf-8") as uit:
            uit.write('{"datum": "2026-12-15T09:00:00", "wat": "half')
        log.noteer(wat="derde", wie="Tom", nu=datetime(2026, 12, 16, 9, 0))
        regels = log.regels()
        self.assertEqual([r["wat"] for r in regels], ["eerste", "derde"])

    def test_herinnering_op_grond_van_het_log(self) -> None:
        log = Onderhoudslog(self.map / "log.jsonl")
        leeg = onderhoud.onderhoudsherinnering(log, nu=datetime(2026, 12, 14))
        self.assertTrue(leeg["aan_de_beurt"])
        log.noteer(wat="keuring", wie="Tom", nu=datetime(2026, 12, 1, 9, 0))
        uit = onderhoud.onderhoudsherinnering(log, nu=datetime(2026, 12, 14, 9, 0))
        self.assertFalse(uit["aan_de_beurt"])
        self.assertEqual(uit["dagen_geleden"], 13)
        oud = onderhoud.onderhoudsherinnering(log, nu=datetime(2028, 1, 1))
        self.assertTrue(oud["aan_de_beurt"])


class KeuringTest(unittest.TestCase):
    def test_reservelezer_meldt_wat_ontbreekt(self) -> None:
        uit = onderhoud.reservelezer({"reservelezer": 1, "reserve-schijf": 2,
                                      "reserve-usb-kabel": 0})
        self.assertEqual(uit["ontbreekt"], ["reserve-usb-kabel"])
        self.assertFalse(uit["compleet"])
        vol = onderhoud.reservelezer({o["naam"]: 1 for o in onderhoud.RESERVE_ONDERDELEN})
        self.assertTrue(vol["compleet"])

    def test_stofvrij_op_een_vaste_termijn(self) -> None:
        uit = onderhoud.stofvrij("2026-01-01", nu=date(2026, 12, 14))
        self.assertTrue(uit["aan_de_beurt"])
        self.assertEqual(uit["volgende"], "2026-07-03")
        niet = onderhoud.stofvrij("2026-12-01", nu=date(2026, 12, 14))
        self.assertFalse(niet["aan_de_beurt"])

    def test_jaarlijkse_keuring_als_afvinklijst(self) -> None:
        uit = onderhoud.jaarlijkse_keuring()
        self.assertEqual(uit["aantal"], len(onderhoud.KEURING))
        self.assertFalse(uit["klaar"])
        self.assertEqual(len(uit["open"]), uit["aantal"])
        alles = onderhoud.jaarlijkse_keuring(set(onderhoud.KEURING))
        self.assertTrue(alles["klaar"])

    def test_afschrijving_komt_precies_uit_op_aanschaf_min_restwaarde(self) -> None:
        uit = onderhoud.afschrijving(2000.0, jaren=4, restwaarde=200.0, vanaf=2026)
        self.assertEqual([r["jaar"] for r in uit["regels"]], [2026, 2027, 2028, 2029])
        self.assertEqual(uit["per_jaar"], 450.0)
        self.assertEqual(uit["regels"][-1]["boekwaarde"], 200.0)
        self.assertAlmostEqual(sum(r["afschrijving"] for r in uit["regels"]), 1800.0, places=2)

    def test_afschrijving_weigert_onmogelijke_getallen(self) -> None:
        with self.assertRaises(ValueError):
            onderhoud.afschrijving(1000.0, jaren=0)
        with self.assertRaises(ValueError):
            onderhoud.afschrijving(1000.0, jaren=5, restwaarde=2000.0)

    def test_beschrijf_noemt_de_reserve_en_de_keuring(self) -> None:
        tekst = onderhoud.beschrijf()
        self.assertIn("reservelezer", tekst)
        self.assertIn("Jaarlijkse keuring", tekst)


if __name__ == "__main__":
    unittest.main()