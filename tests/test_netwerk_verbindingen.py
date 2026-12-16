"""Tests voor groep D (250-boek 54-69): netwerk en verbindingen."""
from __future__ import annotations

import tempfile
import unittest
from datetime import datetime
from pathlib import Path

from doorgifte import netwerk_verbindingen as nv
from doorgifte.netwerk_verbindingen import Netwerklog


class ControleTest(unittest.TestCase):
    def setUp(self) -> None:
        self.map = Path(tempfile.mkdtemp())

    def test_netwerkcontrole_ziet_een_beschrijfbare_map(self) -> None:
        uit = nv.netwerkcontrole(self.map)
        self.assertTrue(uit["bereikbaar"])
        self.assertTrue(uit["beschrijfbaar"])
        self.assertIsNotNone(uit["vrij_bytes"])
        self.assertEqual(list(self.map.iterdir()), [])

    def test_netwerkcontrole_meldt_een_map_die_ontbreekt(self) -> None:
        uit = nv.netwerkcontrole(self.map / "bestaat-niet")
        self.assertFalse(uit["bereikbaar"])
        self.assertIn("geen bestaande map", uit["tekst"])

    def test_doorvoer_meten_meet_naar_de_map_en_laat_niets_achter(self) -> None:
        uit = nv.doorvoer_meten(self.map, proef_mb=4, verwacht=None)
        self.assertTrue(uit["meetbaar"])
        self.assertGreater(uit["mbit_per_s"], 0)
        self.assertGreater(uit["mb_per_s"], 0)
        self.assertEqual(list(self.map.iterdir()), [])

    def test_netwerkschijf_status_waarschuwt_bijna_vol(self) -> None:
        vol = nv.netwerkschijf_status(50, 1000)
        self.assertTrue(vol["bijna_vol"])
        ok = nv.netwerkschijf_status(500, 1000)
        self.assertFalse(ok["bijna_vol"])
        with self.assertRaises(nv.NetwerkError):
            nv.netwerkschijf_status(0, 0)


class ProtocolTest(unittest.TestCase):
    def test_protocol_bestemming_rekent_de_effectieve_doorvoer_uit(self) -> None:
        uit = nv.protocol_bestemming("sftp", link="10 GbE")
        self.assertEqual(uit["protocol"], "SFTP")
        self.assertEqual(uit["poort"], 22)
        self.assertLess(uit["effectief_mbps"], netwerk_verbindingen_link(uit))
        self.assertIn("Mbit/s", uit["tekst"])

    def test_protocol_bestemming_weigert_onbekend_protocol(self) -> None:
        with self.assertRaises(nv.NetwerkError):
            nv.protocol_bestemming("ftp")

    def test_protocol_bestemming_weigert_protocol_als_link(self) -> None:
        with self.assertRaises(nv.NetwerkError):
            nv.protocol_bestemming("smb", link="nfs")


def netwerk_verbindingen_link(uit: dict) -> float:
    """De nominale doorvoer van de link eronder, om mee te vergelijken."""
    from doorgifte import netwerk
    return float(netwerk.verbinding(uit["link"]).praktijk_mbps)


class HerstelTest(unittest.TestCase):
    def test_herstelplan_vindt_het_hervatpunt_en_de_wachttijden(self) -> None:
        uit = nv.herstelplan([
            {"naam": "A", "bytes": 1000, "gekopieerd": 1000},
            {"naam": "B", "bytes": 2000, "gekopieerd": 0},
            {"naam": "C", "bytes": 500, "gekopieerd": 200},
        ])
        self.assertEqual(uit["hervatpunt"], "B")
        self.assertEqual(uit["rest_bytes"], 2300)
        self.assertEqual(uit["open_bestanden"], ["B", "C"])
        self.assertEqual(uit["wachttijden"], [2.0, 4.0, 8.0, 16.0, 32.0])
        self.assertFalse(uit["klaar"])

    def test_herstelplan_met_alles_gedaan_meldt_dat(self) -> None:
        uit = nv.herstelplan([{"naam": "A", "bytes": 10, "gekopieerd": 10}])
        self.assertTrue(uit["klaar"])
        self.assertIsNone(uit["hervatpunt"])
        self.assertIn("niets te hervatten", uit["tekst"])


class RouteTest(unittest.TestCase):
    def test_kies_route_pakt_de_eerste_bereikbare(self) -> None:
        uit = nv.kies_route([
            {"naam": "hoofdserver", "bereikbaar": False, "mbps": 9000},
            {"naam": "reserveserver", "bereikbaar": True, "mbps": 1000},
        ])
        self.assertEqual(uit["gekozen"], "reserveserver")
        self.assertEqual(uit["overgeslagen"], ["hoofdserver"])

    def test_kies_route_zonder_bereikbare_wegen(self) -> None:
        uit = nv.kies_route([{"naam": "a", "bereikbaar": False}])
        self.assertIsNone(uit["gekozen"])
        self.assertIn("Geen enkel netwerkpad", uit["tekst"])

    def test_kies_route_weigert_een_lege_lijst(self) -> None:
        with self.assertRaises(nv.NetwerkError):
            nv.kies_route([])


class VerdelingTest(unittest.TestCase):
    def test_bandbreedteverdeling_laat_ruimte_voor_ander_verkeer(self) -> None:
        uit = nv.bandbreedteverdeling(1000, 800, andere_mbps=100)
        self.assertEqual(uit["ingest_toegestaan_mbps"], 800.0)
        self.assertEqual(uit["tekort_mbps"], 0.0)
        self.assertAlmostEqual(uit["benutting"], 0.8)

    def test_bandbreedteverdeling_meldt_een_tekort(self) -> None:
        uit = nv.bandbreedteverdeling(1000, 900, andere_mbps=300)
        self.assertEqual(uit["ingest_toegestaan_mbps"], 700.0)
        self.assertEqual(uit["tekort_mbps"], 200.0)
        self.assertIn("tekort", uit["tekst"])

    def test_serverprioriteit_vraagt_voorrang_bij_overvraag(self) -> None:
        uit = nv.serverprioriteit(1000, 800, andere_mbps=400)
        self.assertTrue(uit["prioriteit_nodig"])
        self.assertEqual(uit["klasse"], "hoog (DSCP EF)")
        geen = nv.serverprioriteit(1000, 400, andere_mbps=100)
        self.assertFalse(geen["prioriteit_nodig"])


class VpnTest(unittest.TestCase):
    def test_vpn_koppeling_rekent_de_tunnel_door(self) -> None:
        uit = nv.vpn_koppeling("Vestiging Noord", 10 * 1024 ** 3, link="1 GbE")
        self.assertGreater(uit["doorvoer_mbps"], 0)
        self.assertLess(uit["doorvoer_mbps"], 940)
        self.assertEqual(uit["vertraging_ms"], 25.0)
        self.assertIn("Vestiging Noord", uit["tekst"])


class LogboekTest(unittest.TestCase):
    def setUp(self) -> None:
        self.map = Path(tempfile.mkdtemp())

    def test_netwerklog_schrijft_en_leest_terug(self) -> None:
        log = Netwerklog(self.map / "netwerk.jsonl")
        log.noteer(wat="verbinden", doel="nas-01", gelukt=True,
                   nu=datetime(2026, 12, 14, 9, 0))
        log.noteer(wat="kopiëren", doel="nas-01", gelukt=False,
                   nu=datetime(2026, 12, 14, 9, 30), opmerking="time-out")
        regels = log.regels()
        self.assertEqual(len(regels), 2)
        self.assertEqual(regels[0]["resultaat"], "gelukt")
        self.assertEqual(regels[1]["opmerking"], "time-out")

    def test_netwerksamenvatting_telt_gelukt_en_mislukt(self) -> None:
        log = Netwerklog(self.map / "netwerk.jsonl")
        log.noteer(wat="verbinden", doel="a", gelukt=True)
        log.noteer(wat="meten", doel="a", gelukt=True)
        log.noteer(wat="kopiëren", doel="a", gelukt=False)
        uit = nv.netwerksamenvatting(log)
        self.assertEqual(uit["aantal"], 3)
        self.assertEqual(uit["gelukt"], 2)
        self.assertEqual(uit["mislukt"], 1)


class WifiTest(unittest.TestCase):
    def test_wifi_afraden_blokkeert_bij_grote_omvang(self) -> None:
        uit = nv.wifi_afraden("draadloos", omvang_bytes=50 * 1024 ** 3)
        self.assertTrue(uit["draadloos"])
        self.assertEqual(uit["oordeel"], "blokkeren")

    def test_wifi_afraden_waarschuwt_bij_klein_volume(self) -> None:
        uit = nv.wifi_afraden("draadloos", omvang_bytes=1024 ** 3)
        self.assertEqual(uit["oordeel"], "waarschuwen")

    def test_wifi_afraden_laat_bekabeld_met_rust(self) -> None:
        uit = nv.wifi_afraden("bekabeld")
        self.assertFalse(uit["draadloos"])
        self.assertEqual(uit["oordeel"], "in orde")


class LocatieTest(unittest.TestCase):
    def test_tweede_locatie_wijst_de_snelste_weg_aan(self) -> None:
        uit = nv.tweede_locatie(10 * 1024 ** 3, lokaal_mbps=9400, extern_mbps=940)
        self.assertEqual(uit["snelst"], "lokaal")
        self.assertLess(uit["seconden_lokaal"], uit["seconden_extern"])
        self.assertIn("lokaal", uit["tekst"])

    def test_tweede_locatie_weigert_nul_doorvoer(self) -> None:
        with self.assertRaises(nv.NetwerkError):
            nv.tweede_locatie(1000, lokaal_mbps=0, extern_mbps=940)


class WolTest(unittest.TestCase):
    def test_wol_pakket_bouwt_het_echte_pakket(self) -> None:
        uit = nv.wol_pakket("AA:BB:CC:DD:EE:FF")
        self.assertEqual(uit["bytes"], 102)
        self.assertTrue(uit["pakket_hex"].startswith("ff" * 6))
        self.assertEqual(uit["mac"], "aa:bb:cc:dd:ee:ff")
        self.assertEqual(len(bytes.fromhex(uit["pakket_hex"])), 102)

    def test_wol_pakket_weigert_een_verkeerd_adres(self) -> None:
        with self.assertRaises(nv.NetwerkError):
            nv.wol_pakket("niet-een-mac")


class MeerdereDoelenTest(unittest.TestCase):
    def test_meerdere_bestemmingen_neemt_het_traagste_doel(self) -> None:
        uit = nv.meerdere_bestemmingen(10 * 1024 ** 3, [
            {"naam": "snelle-nas", "mbps": 9400},
            {"naam": "trage-nas", "mbps": 940},
        ])
        self.assertEqual(uit["traagste_doel"], "trage-nas")
        self.assertEqual(uit["totaal_seconden"], uit["per_doel"][1]["seconden"])
        self.assertEqual(uit["aantal"], 2)

    def test_meerdere_bestemmingen_weigert_een_lege_lijst(self) -> None:
        with self.assertRaises(nv.NetwerkError):
            nv.meerdere_bestemmingen(1000, [])

    def test_trage_netwerklaag_scheidt_snel_van_traag(self) -> None:
        uit = nv.trage_netwerklaag([
            {"naam": "snelle-nas", "mbps": 9400, "bytes": 10 * 1024 ** 3},
            {"naam": "archief", "mbps": 200, "bytes": 10 * 1024 ** 3},
        ])
        self.assertEqual(uit["lagen"]["snel"]["bronnen"], ["snelle-nas"])
        self.assertEqual(uit["lagen"]["traag"]["bronnen"], ["archief"])
        self.assertLess(uit["lagen"]["snel"]["seconden"], uit["lagen"]["traag"]["seconden"])


class KwaliteitTest(unittest.TestCase):
    def test_verbindingskwaliteit_rekent_verlies_en_jitter_uit(self) -> None:
        uit = nv.verbindingskwaliteit([
            {"vertraging_ms": 10}, {"vertraging_ms": 12}, {"vertraging_ms": 14},
            {"vertraging_ms": 0, "verloren": True},
        ])
        self.assertEqual(uit["aantal"], 4)
        self.assertEqual(uit["verloren"], 1)
        self.assertEqual(uit["verlies_pct"], 25.0)
        self.assertAlmostEqual(uit["gemiddelde_ms"], 12.0)
        self.assertAlmostEqual(uit["jitter_ms"], 2.0)
        self.assertEqual(uit["oordeel"], "let op")

    def test_verbindingskwaliteit_zonder_metingen(self) -> None:
        uit = nv.verbindingskwaliteit([])
        self.assertEqual(uit["aantal"], 0)
        self.assertIn("Geen metingen", uit["tekst"])


class TabelTest(unittest.TestCase):
    def test_alle_optienummers_staan_in_de_tabel(self) -> None:
        nummers = [nummer for nummer, _, _ in nv.OPTIES]
        self.assertEqual(nummers, list(range(54, 70)))

    def test_elke_optie_verwijst_naar_een_bestaande_functie_of_klasse(self) -> None:
        for _, _, functie in nv.OPTIES:
            self.assertTrue(hasattr(nv, functie), functie)

    def test_beschrijf_toont_de_groep_als_tabel(self) -> None:
        tekst = nv.beschrijf()
        self.assertIn("Netwerk en verbindingen", tekst)
        self.assertIn("netwerkcontrole()", tekst)
        self.assertIn("verbindingskwaliteit()", tekst)


if __name__ == "__main__":
    unittest.main()
