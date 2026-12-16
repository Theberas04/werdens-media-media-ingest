"""Tests voor groep B (250-boek 20-36): ingest-prestaties en schrijven."""
from __future__ import annotations

import os
import tempfile
import unittest
from pathlib import Path

from inname import ingest_prestaties
class NetwerkEersteKopieTest(unittest.TestCase):
    def test_plan_zet_netwerk_voor_en_telt_de_tijdlijn(self) -> None:
        uit = ingest_prestaties.netwerk_eerste_kopie(
            8 * 1024 * 1024 * 1024,
            netwerk={"naam": "server", "mbps": 1000},
            ssd_schijven=[{"naam": "SSD-A", "mbps": 500}, {"naam": "SSD-B", "mbps": 500}],
        )
        self.assertEqual([stap["naam"] for stap in uit["plan"]], ["server", "SSD-A", "SSD-B"])
        # 8 GiB bij 1000 MB/s is ruim 8 s; bij 500 MB/s ruim 16 s per SSD.
        self.assertAlmostEqual(uit["plan"][0]["seconden"], 8.2, delta=0.2)
        self.assertAlmostEqual(uit["plan"][1]["seconden"], 16.4, delta=0.2)
        self.assertAlmostEqual(uit["eerste_kopie_seconden"], 8.2, delta=0.2)
        self.assertAlmostEqual(uit["totaal_seconden"], 41.0, delta=0.3)
        self.assertIn("server", uit["tekst"])

    def test_eerste_kopie_wordt_als_eerste_voltooid(self) -> None:
        uit = ingest_prestaties.netwerk_eerste_kopie(
            100 * 1024 * 1024,
            netwerk={"naam": "server", "mbps": 100},
            ssd_schijven=[{"naam": "SSD-A", "mbps": 100}, {"naam": "SSD-B", "mbps": 100}],
        )
        voltooid = [stap["voltooid_na"] for stap in uit["plan"]]
        self.assertEqual(voltooid, sorted(voltooid))
        self.assertLess(uit["plan"][0]["voltooid_na"], uit["plan"][-1]["voltooid_na"])

    def test_waarschuwt_als_netwerk_niet_sneller_is(self) -> None:
        uit = ingest_prestaties.netwerk_eerste_kopie(
            1024,
            netwerk={"naam": "server", "mbps": 200},
            ssd_schijven=[{"naam": "SSD-A", "mbps": 500}],
        )
        self.assertIn("niet sneller", uit["waarschuwing"])
        snel = ingest_prestaties.netwerk_eerste_kopie(
            1024,
            netwerk={"naam": "server", "mbps": 900},
            ssd_schijven=[{"naam": "SSD-A", "mbps": 500}],
        )
        self.assertEqual(snel["waarschuwing"], "")

    def test_onbekende_doorvoer_geeft_geen_verzonnen_tijd(self) -> None:
        uit = ingest_prestaties.netwerk_eerste_kopie(
            1024,
            netwerk={"naam": "server", "mbps": None},
            ssd_schijven=[{"naam": "SSD-A", "mbps": 500}],
        )
        self.assertIsNone(uit["totaal_seconden"])
        self.assertIsNone(uit["plan"][0]["seconden"])

    def test_kijkt_of_het_netwerkpad_beschrijfbaar_en_groot_genoeg_is(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            uit = ingest_prestaties.netwerk_eerste_kopie(
                1024,
                netwerk={"naam": "server", "mbps": 900, "pad": tmp},
                ssd_schijven=[{"naam": "SSD-A", "mbps": 500}],
            )
            self.assertTrue(uit["ruimte"]["beschrijfbaar"])
            self.assertTrue(uit["ruimte"]["past"])
            self.assertEqual(uit["ruimte"]["pad"], tmp)


class ProcesprioriteitTest(unittest.TestCase):
    def test_vertaalt_het_niveau_naar_een_nice_waarde(self) -> None:
        uit = ingest_prestaties.procesprioriteit("hoog", toepassen=False)
        self.assertEqual(uit["nice_doel"], ingest_prestaties.PRIORITEITEN["hoog"])
        self.assertIn("ionice", uit["ioprio_opdracht"])

    @unittest.skipUnless(hasattr(os, "getpriority"),
                         "dit systeem kent geen nice-waarde (Windows)")
    def test_verlaagt_de_prioriteit_echt_als_dat_gevraagd_wordt(self) -> None:
        voor = os.getpriority(os.PRIO_PROCESS, 0)
        niveau = "laag" if voor < ingest_prestaties.PRIORITEITEN["laag"] else "zeerlaag"
        try:
            uit = ingest_prestaties.procesprioriteit(niveau, toepassen=True)
            self.assertTrue(uit["toegepast"])
            self.assertEqual(uit["nice_na"], ingest_prestaties.PRIORITEITEN[niveau])
        finally:
            try:
                os.setpriority(os.PRIO_PROCESS, 0, voor)
            except OSError:
                pass

    @unittest.skipUnless(hasattr(os, "getpriority"),
                         "dit systeem kent geen nice-waarde (Windows)")
    def test_zonder_toepassen_verandert_er_niets(self) -> None:
        voor = os.getpriority(os.PRIO_PROCESS, 0)
        uit = ingest_prestaties.procesprioriteit("laag", toepassen=False)
        self.assertFalse(uit["toegepast"])
        self.assertEqual(uit["nice_voor"], voor)
        self.assertEqual(uit["nice_na"], voor)

    def test_weigert_een_onbekend_niveau(self) -> None:
        with self.assertRaises(ValueError):
            ingest_prestaties.procesprioriteit("oneindig")


class OvernemenTest(unittest.TestCase):
    def setUp(self) -> None:
        self.root = Path(tempfile.mkdtemp())
        self.bron = self.root / "kaart"
        self.bron.mkdir()
        (self.bron / "clip001.mov").write_bytes(b"a" * 1000)
        (self.bron / "clip002.mov").write_bytes(b"b" * 2000)
        (self.bron / "clip003.mov").write_bytes(b"c" * 3000)

    def test_bepaalt_wat_nog_rest_op_het_tweede_werkstation(self) -> None:
        tussen = self.root / "tussen"
        tussen.mkdir()
        (tussen / "clip001.mov").write_bytes(b"a" * 1000)   # klaar
        (tussen / "clip002.mov").write_bytes(b"b" * 500)    # onvolledig
        uit = ingest_prestaties.overnemen(self.bron, tussen, doorvoer_mbps=100)
        self.assertEqual(uit["klaar"], ["clip001.mov"])
        self.assertEqual(sorted(uit["ontbreekt"]), ["clip002.mov", "clip003.mov"])
        self.assertEqual(uit["rest_bytes"], 5000)
        self.assertEqual(uit["hervatpunt"], "clip002.mov")  # kleinste eerst
        self.assertFalse(uit["af"])
        self.assertIsNotNone(uit["seconden"])

    def test_zonder_tussenmap_rest_alles(self) -> None:
        uit = ingest_prestaties.overnemen(self.bron, self.root / "bestaat-niet",
                                          doorvoer_mbps=50)
        self.assertEqual(len(uit["ontbreekt"]), 3)
        self.assertEqual(uit["totaal_bestanden"], 3)
        self.assertEqual(uit["klaar"], [])

    def test_als_alles_al_op_het_tweede_werkstation_staat(self) -> None:
        tussen = self.root / "klaar"
        tussen.mkdir()
        for naam, grootte in (("clip001.mov", 1000), ("clip002.mov", 2000), ("clip003.mov", 3000)):
            (tussen / naam).write_bytes(b"x" * grootte)
        uit = ingest_prestaties.overnemen(self.bron, tussen, doorvoer_mbps=100)
        self.assertTrue(uit["af"])
        self.assertIsNone(uit["hervatpunt"])
        self.assertIn("niets over te nemen", uit["tekst"])

    def test_weigert_een_bron_die_geen_map_is(self) -> None:
        with self.assertRaises(NotADirectoryError):
            ingest_prestaties.overnemen(self.root / "geen-kaart", self.root, doorvoer_mbps=100)


class LeespatroonTest(unittest.TestCase):
    def test_sequentiele_volgorde_bespaart_zoekbeweging(self) -> None:
        uit = ingest_prestaties.leespatroon([
            {"naam": "e", "start": 800, "bytes": 100},
            {"naam": "a", "start": 0, "bytes": 100},
            {"naam": "c", "start": 400, "bytes": 100},
        ])
        self.assertEqual(uit["volgorde"], ["a", "c", "e"])
        self.assertTrue(uit["sequentieel"])
        self.assertGreater(uit["besparing"], 0)

    def test_zonder_sequentieel_toegestaan_blijft_de_volgorde_staan(self) -> None:
        gegeven = [{"naam": "e", "start": 800, "bytes": 100},
                   {"naam": "a", "start": 0, "bytes": 100}]
        uit = ingest_prestaties.leespatroon(gegeven, sequentieel_toegestaan=False)
        self.assertEqual(uit["volgorde"], ["e", "a"])
        self.assertFalse(uit["sequentieel"])
        self.assertEqual(uit["besparing"], 0)

    def test_meet_met_echte_blokgroottes(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            bestand = Path(tmp) / "stuk.bin"
            bestand.write_bytes(b"x" * (2 * 1024 * 1024))
            uit = ingest_prestaties.meet_blokgrootte(
                bestand, blokgroottes=(64 * 1024, 1024 * 1024))
            self.assertEqual(uit["bytes"], 2 * 1024 * 1024)
            self.assertEqual(len(uit["metingen"]), 2)
            for meting in uit["metingen"]:
                self.assertGreater(meting["mbps"], 0)
            self.assertIn(uit["beste_blokgrootte"], (64 * 1024, 1024 * 1024))
            self.assertIn("Snelste blokgrootte", uit["tekst"])

    def test_meet_weigert_een_map(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            with self.assertRaises(FileNotFoundError):
                ingest_prestaties.meet_blokgrootte(Path(tmp))


class BeschrijvingTest(unittest.TestCase):
    def test_optietabel_bevat_de_vier_nieuwe_opties(self) -> None:
        nummers = [rij["nummer"] for rij in ingest_prestaties.OPTIES]
        self.assertEqual(nummers, [22, 26, 30, 31])
        for rij in ingest_prestaties.OPTIES:
            self.assertTrue(hasattr(ingest_prestaties, rij["functienaam"]))

    def test_beschrijf_toont_de_groep_en_de_al_gebouwde_opties(self) -> None:
        tekst = ingest_prestaties.beschrijf()
        self.assertIn("Netwerkopslag als eerste kopie", tekst)
        self.assertIn("netwerk_eerste_kopie", tekst)
        self.assertIn("Al gebouwd", tekst)
        self.assertIn("Parallelle stromen", tekst)

    def test_tabel_is_op_nummer_gesorteerd(self) -> None:
        nummers = [rij["nummer"] for rij in ingest_prestaties.tabel()]
        self.assertEqual(nummers, sorted(nummers))
        self.assertEqual(nummers[0], 20)
        self.assertEqual(nummers[-1], 36)


if __name__ == "__main__":
    unittest.main()
