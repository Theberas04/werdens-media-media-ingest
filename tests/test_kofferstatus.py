"""Toetsen op de kofferstatus: het bericht, de leeftijd, de dienst en de hartslag.

De koffer reist mee met de productie, dus de status moet ook kloppen als er géén verbinding is. Dat
is de kern van deze tests: een ontbrekend of oud bericht mag nooit als "alles in orde" gelezen
worden.
"""
from __future__ import annotations

import json
import tempfile
import unittest
import urllib.error
import urllib.request
from datetime import datetime, timedelta, timezone
from pathlib import Path

from applicatie.kofferstatus import (
    VEROUDERD_NA_SECONDEN, Hartslag, bouw_status, haal_status_op, koffers_uit_instelling,
    lees_status, publiceer_status, schijf_naam, schijven_van, schrijf_status, statushaam,
    status_url, statusregel,
)
from applicatie.statusserver import StatusServer


class KofferstatusTest(unittest.TestCase):
    def setUp(self):
        self.tijdelijk = tempfile.TemporaryDirectory()
        self.map = Path(self.tijdelijk.name)

    def tearDown(self):
        self.tijdelijk.cleanup()

    def test_bericht_bevat_alleen_wat_er_echt_is(self):
        bericht = bouw_status(machine="Koffer-01", versie="0.9.33", kaart="CAM-A-001",
                              productie="Serie X", voortgang={"files_done": 3, "files_total": 10,
                                                              "percent": 30.0, "mbps": 480.5})
        self.assertEqual(bericht["machine"], "Koffer-01")
        self.assertEqual(bericht["kaart"], "CAM-A-001")
        self.assertEqual(bericht["voortgang"]["percent"], 30.0)
        self.assertTrue(bericht["tijd"].endswith("+00:00"))
        # Wat niet is meegegeven staat er niet in; geen nullen die als "klaar" lezen.
        self.assertNotIn("schijven", bericht)
        self.assertNotIn("waarschuwingen", bericht)
        self.assertNotIn("temperatuur", bericht)

    def test_voortgang_neemt_alleen_bekende_velden_over(self):
        bericht = bouw_status(machine="K", voortgang={"percent": 12.0, "onzin": "weg"})
        self.assertEqual(bericht["voortgang"], {"percent": 12.0})

    def test_schrijven_en_lezen_geeft_een_vers_bericht(self):
        pad = self.map / "kofferstatus-test.json"
        schrijf_status(pad, bouw_status(machine="K", activiteit="inname"))
        gelezen = lees_status(pad)
        self.assertTrue(gelezen["gevonden"])
        self.assertFalse(gelezen["verouderd"])
        self.assertEqual(gelezen["status"]["activiteit"], "inname")
        self.assertLess(gelezen["leeftijd_seconden"], 5)
        self.assertFalse(list(self.map.glob("*.deel")), "half weggeschreven bestand blijven staan")

    def test_twee_schrijvers_tegelijk_laten_geen_half_bestand_achter(self):
        """De hartslag en een handmatige tik mogen elkaars status niet overschrijven."""
        import threading

        pad = self.map / "kofferstatus.json"

        def schrijf(machine: str) -> None:
            for _ in range(25):
                schrijf_status(pad, bouw_status(machine=machine, activiteit="inname"))

        draden = [threading.Thread(target=schrijf, args=(naam,)) for naam in ("Koffer-A", "Koffer-B")]
        for draad in draden:
            draad.start()
        for draad in draden:
            draad.join(timeout=10)
        gelezen = lees_status(pad)
        self.assertTrue(gelezen["gevonden"], gelezen["reden"])
        self.assertIn(gelezen["status"]["machine"], ("Koffer-A", "Koffer-B"))
        self.assertEqual(list(self.map.glob("*.deel")), [])

    def test_ontbrekend_bestand_is_een_uitkomst_met_reden(self):
        gelezen = lees_status(self.map / "niets.json")
        self.assertFalse(gelezen["gevonden"])
        self.assertTrue(gelezen["verouderd"])
        self.assertIn("geen statusbestand", gelezen["reden"])
        self.assertIn("Geen bericht", statusregel(gelezen))

    def test_onleesbaar_bestand_wordt_gemeld(self):
        pad = self.map / "kapot.json"
        pad.write_text("{dit is geen json", encoding="utf-8")
        gelezen = lees_status(pad)
        self.assertFalse(gelezen["gevonden"])
        self.assertIn("onleesbaar", gelezen["reden"])

    def test_oud_bericht_heet_verouderd(self):
        oud = datetime.now(timezone.utc) - timedelta(seconds=VEROUDERD_NA_SECONDEN + 60)
        pad = self.map / "oud.json"
        schrijf_status(pad, bouw_status(machine="K", nu=oud, activiteit="inname"))
        gelezen = lees_status(pad)
        self.assertTrue(gelezen["verouderd"])
        self.assertGreater(gelezen["leeftijd_seconden"], VEROUDERD_NA_SECONDEN)
        self.assertIn("oud", gelezen["reden"])
        self.assertIn("laatste bericht", statusregel(gelezen))

    def test_bericht_zonder_leesbaar_tijdstip_telt_als_verouderd(self):
        pad = self.map / "geentijd.json"
        pad.write_text(json.dumps({"machine": "K", "tijd": "geen datum"}), encoding="utf-8")
        gelezen = lees_status(pad)
        self.assertTrue(gelezen["verouderd"])
        self.assertIsNone(gelezen["leeftijd_seconden"])
        self.assertIn("tijdstip", gelezen["reden"])

    def test_statusregel_noemt_machine_activiteit_en_leeftijd(self):
        pad = self.map / "regel.json"
        schrijf_status(pad, bouw_status(machine="Koffer-01", activiteit="inname", kaart="CAM-A-001",
                                        voortgang={"percent": 42.0},
                                        waarschuwingen=["schijf B bijna vol"]))
        regel = statusregel(lees_status(pad))
        self.assertIn("Koffer-01: inname", regel)
        self.assertIn("42.0%", regel)
        self.assertIn("CAM-A-001", regel)
        self.assertIn("s geleden", regel)
        self.assertIn("1 waarschuwing", regel)

    def test_statusregel_valt_terug_op_bestandstelling(self):
        pad = self.map / "teller.json"
        schrijf_status(pad, bouw_status(machine="K", voortgang={"files_done": 4, "files_total": 9}))
        self.assertIn("4/9", statusregel(lees_status(pad)))

    def test_schijven_van_meet_echte_ruimte_en_meldt_wat_niet_kan(self):
        schijven = schijven_van([self.map, self.map / "bestaat-niet"])
        echt = schijven[0]
        self.assertTrue(echt["meetbaar"])
        self.assertGreater(echt["totaal"], 0)
        self.assertIn(echt["oordeel"], ("ruim", "let op", "krap"))
        ontbrekend = schijven[1]
        self.assertFalse(ontbrekend["meetbaar"])
        self.assertIn("niet te meten", ontbrekend["reden"])

    def test_publiceer_naar_een_map_met_de_machinenaam_erin(self):
        doel = self.map / "cloud"
        status = bouw_status(machine="Koffer 01 (set)", activiteit="inname")
        uitkomst = publiceer_status(status, doel)
        self.assertEqual(Path(uitkomst["pad"]).name, "kofferstatus-Koffer-01-set.json")
        self.assertTrue((doel / "kofferstatus-Koffer-01-set.json").is_file())
        self.assertEqual(lees_status(doel / "kofferstatus-Koffer-01-set.json")["status"]["machine"],
                         "Koffer 01 (set)")

    def test_statushaam_maakt_een_veilige_naam(self):
        self.assertEqual(statushaam("KOFFER/01:set"), "kofferstatus-KOFFER-01-set.json")
        self.assertEqual(statushaam(""), "kofferstatus-koffer.json")
        self.assertEqual(schijf_naam(Path("/mnt/ssd-b/")), "ssd-b")

    def test_status_url_accepteert_kaal_adres_poort_en_volledige_url(self):
        self.assertEqual(status_url("192.168.1.40"), "http://192.168.1.40:8080/status.json")
        self.assertEqual(status_url("192.168.1.40:9000"), "http://192.168.1.40:9000/status.json")
        self.assertEqual(status_url("http://koffer.local/status.json"),
                         "http://koffer.local/status.json")
        with self.assertRaises(ValueError):
            status_url("   ")

    def test_kofferlijst_uit_instellingen_meldt_onzin(self):
        koffers = koffers_uit_instelling("set=192.168.1.40, montage=192.168.1.41:9000")
        self.assertEqual([k["naam"] for k in koffers], ["set", "montage"])
        self.assertEqual(koffers[0]["url"], "http://192.168.1.40:8080/status.json")
        met_fout = koffers_uit_instelling("set=192.168.1.40, kapot=")
        self.assertTrue(any("fout" in k for k in met_fout))

    def test_haal_status_op_leest_het_antwoord_van_een_koffer(self):
        lichaam = json.dumps(bouw_status(machine="K", activiteit="controle")).encode("utf-8")

        class Antwoord:
            def read(self_inner):
                return lichaam

            def __enter__(self_inner):
                return self_inner

            def __exit__(self_inner, *uitsluitend):
                return False

        gelezen = haal_status_op("http://k.example/status.json", opener=lambda *_a, **_k: Antwoord())
        self.assertTrue(gelezen["gevonden"])
        self.assertEqual(gelezen["bron"], "netwerk")
        self.assertEqual(gelezen["status"]["activiteit"], "controle")
        self.assertIn("reactietijd_seconden", gelezen)

    def test_haal_status_op_meldt_een_stille_koffer(self):
        def stuk(*_a, **_k):
            raise urllib.error.URLError("geen route naar gastheer")

        gelezen = haal_status_op("http://k.example/status.json", opener=stuk)
        self.assertFalse(gelezen["gevonden"])
        self.assertIn("geen antwoord", gelezen["reden"])


class HartslagTest(unittest.TestCase):
    def setUp(self):
        self.tijdelijk = tempfile.TemporaryDirectory()
        self.map = Path(self.tijdelijk.name)
        self.pad = self.map / "kofferstatus-test.json"

    def tearDown(self):
        self.tijdelijk.cleanup()

    def test_tik_schrijft_en_bijwerken_neemt_velden_over(self):
        hartslag = Hartslag(self.pad, machine="Koffer-01", versie="0.9.33")
        hartslag.bijwerken(activiteit="inname", kaart="CAM-B-002", voortgang={"percent": 7.5})
        hartslag.tik()
        gelezen = lees_status(self.pad)
        self.assertEqual(gelezen["status"]["kaart"], "CAM-B-002")
        self.assertEqual(gelezen["status"]["voortgang"]["percent"], 7.5)
        self.assertEqual(gelezen["status"]["versie"], "0.9.33")

    def test_hartslag_loopt_en_stopt_met_een_rustbericht(self):
        hartslag = Hartslag(self.pad, machine="K", interval=1.0)
        hartslag.bijwerken(activiteit="inname")
        hartslag.start()
        hartslag.stop()
        gelezen = lees_status(self.pad)
        self.assertTrue(gelezen["gevonden"])
        self.assertEqual(gelezen["status"]["activiteit"], "rust")
        self.assertEqual(hartslag.fouten, [])

    def test_publiceren_mislukt_niet_stil_maar_komt_in_de_fouten(self):
        # Een pad onder een bestáánd bestand kan op geen enkel systeem worden aangemaakt. Dat is
        # hier de manier om een mislukte publicatie op te wekken: een alleen-lezen map werkt niet,
        # want op Windows maakt chmod een map niet onbeschrijfbaar (daar zakte deze test op).
        blokker = self.pad.parent / "geen-map"
        blokker.write_text("dit is een bestand, geen map", encoding="utf-8")
        hartslag = Hartslag(self.pad, machine="K", doel=blokker / "onder")
        hartslag.tik()
        self.assertTrue(lees_status(self.pad)["gevonden"], "lokale status moet er toch staan")
        self.assertTrue(hartslag.fouten, "een mislukte publicatie moet gemeld worden")

    def test_schrijffout_legt_de_inname_niet_stil(self):
        def kapot(_status):
            raise OSError("schijf vol")

        hartslag = Hartslag(self.pad, machine="K", schrijver=kapot)
        with self.assertRaises(OSError):
            hartslag.tik()


class StatusServerTest(unittest.TestCase):
    def setUp(self):
        self.tijdelijk = tempfile.TemporaryDirectory()
        self.pad = Path(self.tijdelijk.name) / "kofferstatus.json"

    def tearDown(self):
        self.tijdelijk.cleanup()

    def test_status_json_wordt_echt_over_http_geserveerd(self):
        schrijf_status(self.pad, bouw_status(machine="Koffer-01", activiteit="inname",
                                             voortgang={"percent": 55.0}))
        with StatusServer(self.pad, poort=0, host="127.0.0.1") as dienst:
            with urllib.request.urlopen(dienst.url, timeout=5) as antwoord:
                self.assertEqual(antwoord.status, 200)
                bericht = json.loads(antwoord.read().decode("utf-8"))
            self.assertEqual(bericht["machine"], "Koffer-01")
            self.assertEqual(bericht["voortgang"]["percent"], 55.0)
            # De pagina voor een scherm op de set hangt aan hetzelfde adres.
            pagina = urllib.request.urlopen(dienst.url.replace("/status.json", "/"), timeout=5)
            self.assertIn(b"KOFFERSTATUS", pagina.read())
            with self.assertRaises(urllib.error.HTTPError) as fout:
                urllib.request.urlopen(dienst.url.replace("/status.json", "/onzin"), timeout=5)
            self.assertEqual(fout.exception.code, 404)

    def test_zonder_statusbestand_antwoordt_de_dienst_eerlijk(self):
        with StatusServer(self.pad, poort=0, host="127.0.0.1") as dienst:
            with self.assertRaises(urllib.error.HTTPError) as fout:
                urllib.request.urlopen(dienst.url, timeout=5)
            self.assertEqual(fout.exception.code, 404)
            lichaam = json.loads(fout.exception.read().decode("utf-8"))
            self.assertFalse(lichaam["gevonden"])
            self.assertIn("geen statusbestand", lichaam["reden"])

    def test_stoppen_laat_de_poort_weer_vrij(self):
        dienst = StatusServer(self.pad, poort=0, host="127.0.0.1").start()
        poort = dienst.poort
        dienst.stop()
        self.assertGreater(poort, 0)
        tweede = StatusServer(self.pad, poort=poort, host="127.0.0.1").start()
        self.assertEqual(tweede.poort, poort)
        tweede.stop()


class LocatieInStatusTest(unittest.TestCase):
    """De plaats van een koffer hoort in het statusbericht, met de eerlijke gevallen erin.

    De studio moet kunnen zien waar een koffer staat. Dat weet alleen de machine zelf, dus de plaats
    reist mee in het bericht. Een leeg veld mag niet als "hier" lezen: staat er niets, dan komt het
    veld er niet in en zegt het scherm dat er niets gemeld is.
    """

    def setUp(self):
        self.tijdelijk = tempfile.TemporaryDirectory()
        self.map = Path(self.tijdelijk.name)

    def tearDown(self):
        self.tijdelijk.cleanup()

    def test_de_plaats_gaat_mee_in_het_bericht(self):
        bericht = bouw_status(machine="SET-02",
                              locatie={"naam": "Set 2", "adres": "Hilversum",
                                       "lat": 52.0907, "lon": 5.1214})
        self.assertEqual(bericht["locatie"]["naam"], "Set 2")
        self.assertEqual(bericht["locatie"]["adres"], "Hilversum")
        self.assertEqual(bericht["locatie"]["lat"], 52.0907)

    def test_lege_velden_blijven_uit_het_bericht(self):
        bericht = bouw_status(machine="SET-02",
                              locatie={"naam": "Set 2", "adres": "", "lat": None, "lon": None})
        self.assertEqual(bericht["locatie"], {"naam": "Set 2"})

    def test_zonder_plaats_komt_er_geen_locatieveld(self):
        self.assertNotIn("locatie", bouw_status(machine="SET-02"))
        self.assertNotIn("locatie", bouw_status(machine="SET-02", locatie={}))
        self.assertNotIn("locatie", bouw_status(machine="SET-02",
                                                locatie={"naam": "", "adres": "", "lat": "", "lon": None}))

    def test_de_hartslag_neemt_de_plaats_mee_in_elk_volgend_bericht(self):
        gezien = []
        hartslag = Hartslag(self.map / "kofferstatus.json", machine="SET-02",
                            schrijver=lambda status: gezien.append(status) or {"pad": "", "bytes": 0})
        hartslag.tik()
        self.assertNotIn("locatie", gezien[-1])
        hartslag.bijwerken(locatie={"naam": "Set 3", "adres": "Oosterpark", "lat": 52.358, "lon": 4.911})
        hartslag.tik()
        self.assertEqual(gezien[-1]["locatie"]["naam"], "Set 3")
        self.assertEqual(gezien[-1]["locatie"]["adres"], "Oosterpark")

    def test_een_gepubliceerde_stand_bevat_de_plaats(self):
        schrijf_status(self.map / statushaam("SET-02"),
                       bouw_status(machine="SET-02", locatie={"naam": "Set 2", "lat": 52.0907,
                                                              "lon": 5.1214}))
        gelezen = lees_status(self.map / statushaam("SET-02"))
        self.assertEqual(gelezen["status"]["locatie"]["naam"], "Set 2")


if __name__ == "__main__":
    unittest.main()
