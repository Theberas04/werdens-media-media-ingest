"""Tests voor de signalering (500-boek 168, 170, 286).

Hier wordt niets nagebootst met tekst alleen: er komt een echte HTTP-server en een
echte socket-server langs die op 127.0.0.1 luisteren en controleren wat er werkelijk
aankomt. Wat niet na te gaan is — er hangt hier geen lamp en er staat geen bureaublad
— staat per kanaal eerlijk in de tests benoemd.
"""
from __future__ import annotations

import http.server
import json
import socket
import socketserver
import threading
import time
import unittest
import urllib.parse

from doorgifte import signalering
from doorgifte.signalering import Statuslamp, lees_opdracht, toestand_naar_kleur

# --------------------------------------------------------------------------
# Nagebouwde servers op 127.0.0.1
# --------------------------------------------------------------------------


def vrije_poort() -> int:
    """Een poort waar nu niets luistert (voor de onbereikbare gevallen)."""
    with socket.socket() as tijdelijk:
        tijdelijk.bind(("127.0.0.1", 0))
        return tijdelijk.getsockname()[1]


class Opvangend(http.server.BaseHTTPRequestHandler):
    """Een HTTP-server die onthoudt wat er werkelijk aankomt."""

    def do_POST(self):  # noqa: N802 - naam hoort bij BaseHTTPRequestHandler
        lengte = int(self.headers.get("Content-Length") or 0)
        lichaam = self.rfile.read(lengte) if lengte else b""
        self.server.gevangen.append({
            "methode": self.command,
            "pad": self.path,
            "koppen": {k: v for k, v in self.headers.items()},
            "lichaam": lichaam,
        })
        self.send_response(200)
        self.end_headers()
        self.wfile.write(b"ok")

    def log_message(self, *args):  # geen ruis op de uitvoer van de test
        pass


class HttpOpvang:
    """Contextmanager rond een ThreadingHTTPServer op 127.0.0.1."""

    def __init__(self):
        self.server = http.server.ThreadingHTTPServer(("127.0.0.1", 0), Opvangend)
        self.server.gevangen = []
        self.draad = threading.Thread(target=self.server.serve_forever, daemon=True)

    @property
    def adres(self) -> str:
        return f"http://127.0.0.1:{self.server.server_address[1]}/meld"

    def __enter__(self):
        self.draad.start()
        return self

    def __exit__(self, *uitzondering):
        self.server.shutdown()
        self.server.server_close()
        self.draad.join(timeout=2)


class RelaisHandler(socketserver.BaseRequestHandler):
    """Een socket-server die de ontvangen bytes onthoudt."""

    def handle(self):
        self.request.settimeout(2)
        try:
            self.server.ontvangen.append(self.request.recv(4096))
        except OSError:
            pass


class SocketOpvang:
    """Contextmanager rond een ThreadingTCPServer op 127.0.0.1."""

    def __init__(self):
        self.server = socketserver.ThreadingTCPServer(("127.0.0.1", 0), RelaisHandler)
        self.server.daemon_threads = True
        self.server.ontvangen = []
        self.draad = threading.Thread(target=self.server.serve_forever, daemon=True)

    @property
    def poort(self) -> int:
        return self.server.server_address[1]

    def wacht_op_ontvangst(self, aantal: int = 1, timeout: float = 2.0) -> None:
        """Wacht tot de ontvanger de bytes echt gelezen heeft.

        Zonder dit zit er een wedloop in: `stuur_lamp` is klaar zodra de bytes de deur uit zijn,
        maar de server moet de verbinding nog aannemen en lezen. Verlaat de test de context eerder,
        dan neemt `shutdown()` de verbinding mee en blijft `ontvangen` leeg — de ene keer wel, de
        andere keer niet, en dan valt de test om op `0 != 1` precies zoals hier is gebeurd.
        """
        einde = time.monotonic() + timeout
        while time.monotonic() < einde and len(self.server.ontvangen) < aantal:
            time.sleep(0.01)

    def __enter__(self):
        self.draad.start()
        return self

    def __exit__(self, *uitzondering):
        self.server.shutdown()
        self.server.server_close()
        self.draad.join(timeout=2)


# --------------------------------------------------------------------------
# 168: Pushmelding tegen een nagebouwde HTTP-server
# --------------------------------------------------------------------------


class PushmeldingTest(unittest.TestCase):
    """168 — een verzoek dat echt de deur uitgaat; aankomst wordt gecontroleerd."""

    def test_ntfy_vorm_komt_met_titel_in_de_kop_en_tekst_als_inhoud(self):
        with HttpOpvang() as opvang:
            uitkomst = signalering.stuur_ntfy(
                opvang.adres, "Kaart CAM-A-001 is klaar", titel="Ingest klaar")
            self.assertTrue(uitkomst["verstuurd"])
            self.assertEqual(uitkomst["vorm"], "ntfy")
        self.assertEqual(len(opvang.server.gevangen), 1)
        verzoek = opvang.server.gevangen[0]
        self.assertEqual(verzoek["methode"], "POST")
        self.assertEqual(verzoek["lichaam"], b"Kaart CAM-A-001 is klaar")
        self.assertEqual(verzoek["koppen"].get("Title"), "Ingest klaar")

    def test_json_vorm_komt_als_klein_json_bericht_aan(self):
        with HttpOpvang() as opvang:
            uitkomst = signalering.stuur_webhook_json(
                opvang.adres, "Kaart CAM-B-002 is klaar", titel="Klaar")
            self.assertTrue(uitkomst["verstuurd"])
            self.assertEqual(uitkomst["vorm"], "json")
        verzoek = opvang.server.gevangen[0]
        gezonden = json.loads(verzoek["lichaam"].decode("utf-8"))
        self.assertEqual(gezonden["titel"], "Klaar")
        self.assertEqual(gezonden["bericht"], "Kaart CAM-B-002 is klaar")
        self.assertIn("application/json", verzoek["koppen"].get("Content-Type", ""))

    def test_stuur_pushmelding_kiest_de_gevraagde_vorm(self):
        with HttpOpvang() as opvang:
            signalering.stuur_pushmelding(opvang.adres, "tekst", titel="kop", vorm="ntfy")
            signalering.stuur_pushmelding(opvang.adres, "tekst", titel="kop", vorm="json")
        self.assertEqual(opvang.server.gevangen[0]["koppen"].get("Title"), "kop")
        self.assertIn(b"titel", opvang.server.gevangen[1]["lichaam"])

    def test_onbekende_vorm_wordt_eerlijk_gemeld(self):
        uitkomst = signalering.stuur_pushmelding("http://127.0.0.1:1/x", "tekst", vorm="rooksignaal")
        self.assertFalse(uitkomst["verstuurd"])
        self.assertIn("Onbekende vorm", uitkomst["fout"])

    def test_zonder_adres_wordt_dat_gezegd(self):
        uitkomst = signalering.stuur_pushmelding("", "tekst")
        self.assertFalse(uitkomst["verstuurd"])
        self.assertIn("Geen adres", uitkomst["fout"])

    def test_onbereikbaar_adres_geeft_een_eerlijk_antwoord(self):
        adres = f"http://127.0.0.1:{vrije_poort()}/meld"
        uitkomst = signalering.stuur_ntfy(adres, "tekst", titel="kop")
        self.assertFalse(uitkomst["verstuurd"])
        self.assertEqual(uitkomst["kanaal"], "pushmelding")
        self.assertIn("geen verbinding", uitkomst["fout"])


# --------------------------------------------------------------------------
# 170: het statuslampje, de opdracht en de kleur
# --------------------------------------------------------------------------


class LampkleurTest(unittest.TestCase):
    def test_elke_toestand_heeft_zijn_kleur(self):
        self.assertEqual(toestand_naar_kleur("klaar"), "groen")
        self.assertEqual(toestand_naar_kleur("bezig"), "blauw")
        self.assertEqual(toestand_naar_kleur("wachten"), "geel")
        self.assertEqual(toestand_naar_kleur("storing"), "rood")

    def test_de_zwaarste_toestand_wint(self):
        self.assertEqual(toestand_naar_kleur("klaar", "bezig"), "blauw")
        self.assertEqual(toestand_naar_kleur("klaar", "wachten", "bezig"), "geel")
        self.assertEqual(toestand_naar_kleur("klaar", "storing", "bezig"), "rood")
        self.assertEqual(toestand_naar_kleur("storing", "storing"), "rood")

    def test_zonder_toestand_is_de_lamp_uit(self):
        self.assertEqual(toestand_naar_kleur(), "uit")

    def test_een_onbekende_toestand_wordt_geweigerd(self):
        with self.assertRaises(ValueError):
            toestand_naar_kleur("onweer")


class LampopdrachtTest(unittest.TestCase):
    def test_formaat_en_ontleding_passen_bij_elkaar(self):
        ruw = signalering.formaat_opdracht("groen")
        self.assertTrue(ruw.endswith(b"\n"))
        ontleed = lees_opdracht(ruw)
        self.assertTrue(ontleed["geldig"])
        self.assertEqual(ontleed["kleur"], "groen")

    def test_rommel_wordt_niet_als_lampopdracht_gezien(self):
        self.assertFalse(lees_opdracht(b"hallo daar").get("geldig"))
        self.assertFalse(lees_opdracht(b'{"iets": 1}').get("geldig"))


class LampSocketTest(unittest.TestCase):
    """170 — de opdracht gaat als echte bytes over een socket; aankomst gecontroleerd."""

    def test_de_kleur_komt_werkelijk_aan_bij_de_nagebouwde_lamp(self):
        with SocketOpvang() as opvang:
            uitkomst = signalering.stuur_lamp("rood", adres="127.0.0.1", poort=opvang.poort)
            self.assertTrue(uitkomst["verzonden"])
            self.assertEqual(uitkomst["kleur"], "rood")
            opvang.wacht_op_ontvangst()
        self.assertEqual(len(opvang.server.ontvangen), 1)
        ontleed = lees_opdracht(opvang.server.ontvangen[0])
        self.assertTrue(ontleed["geldig"])
        self.assertEqual(ontleed["kleur"], "rood")

    def test_een_onbereikbare_lamp_wordt_eerlijk_gemeld(self):
        uitkomst = signalering.stuur_lamp("groen", adres="127.0.0.1", poort=vrije_poort())
        self.assertFalse(uitkomst["verzonden"])
        self.assertIn("Geen verbinding", uitkomst["fout"])

    def test_een_instelbare_transportlaag_wordt_gebruikt(self):
        opgevangen: list[tuple] = []

        def nep_transport(adres, poort, opdracht, *, timeout):
            opgevangen.append((adres, poort, lees_opdracht(opdracht)["kleur"]))
            return {"verzonden": True, "transport": "nep"}

        uitkomst = signalering.stuur_lamp("geel", adres="lamp.intern", poort=4711,
                                          transport=nep_transport)
        self.assertTrue(uitkomst["verzonden"])
        self.assertEqual(uitkomst["transport"], "nep")
        self.assertEqual(opgevangen, [("lamp.intern", 4711, "geel")])


# --------------------------------------------------------------------------
# 286: de hartslag en de bereikbaarheid
# --------------------------------------------------------------------------


class HartslagTest(unittest.TestCase):
    def test_binnen_de_hartslag_niets_opnieuw(self):
        self.assertFalse(signalering.moet_opnieuw(1000.0, 1020.0, hartslag_seconden=30))
        self.assertEqual(
            signalering.kleur_op_tijdstip(1000.0, 1020.0, kleur="groen", hartslag_seconden=30),
            "groen")

    def test_op_de_hartslag_weer_opnieuw(self):
        self.assertTrue(signalering.moet_opnieuw(1000.0, 1030.0, hartslag_seconden=30))

    def test_een_gemiste_hartslag_laat_de_lamp_terugvallen_op_uit(self):
        self.assertEqual(
            signalering.kleur_op_tijdstip(1000.0, 1040.0, kleur="rood", hartslag_seconden=30),
            "uit")


class StatuslampTest(unittest.TestCase):
    def _lamp(self, klok):
        opgevangen: list[bytes] = []

        def nep_transport(adres, poort, opdracht, *, timeout):
            opgevangen.append(opdracht)
            return {"verzonden": True, "transport": "nep"}

        lamp = Statuslamp("lamp.intern", poort=4711, hartslag_seconden=30,
                          transport=nep_transport, klok=lambda: klok["nu"])
        return lamp, opgevangen

    def test_zet_stuurt_en_onthoudt_het_tijdstip(self):
        klok = {"nu": 1000.0}
        lamp, opgevangen = self._lamp(klok)
        uitkomst = lamp.zet("groen")
        self.assertTrue(uitkomst["verzonden"])
        self.assertEqual(lees_opdracht(opgevangen[0])["kleur"], "groen")
        self.assertEqual(lamp.laatst_gezet, 1000.0)
        self.assertFalse(lamp.moet_opnieuw())

    def test_opnieuw_op_het_juiste_tijdstip(self):
        klok = {"nu": 1000.0}
        lamp, opgevangen = self._lamp(klok)
        lamp.zet("groen")
        klok["nu"] = 1029.0
        self.assertFalse(lamp.moet_opnieuw())
        klok["nu"] = 1030.0
        self.assertTrue(lamp.moet_opnieuw())

    def test_tik_stuurt_de_kleur_opnieuw_als_de_hartslag_verstreek(self):
        klok = {"nu": 1000.0}
        lamp, opgevangen = self._lamp(klok)
        lamp.zet("rood")
        klok["nu"] = 1010.0
        niets = lamp.tik()
        self.assertFalse(niets["verzonden"])
        self.assertEqual(niets["gedaan"], "niets")
        klok["nu"] = 1030.0
        opnieuw = lamp.tik()
        self.assertTrue(opnieuw["verzonden"])
        self.assertEqual(opnieuw["gedaan"], "opnieuw")
        self.assertEqual(lees_opdracht(opgevangen[-1])["kleur"], "rood")

    def test_een_lamp_die_miste_wordt_eerst_uit_en_dan_gekleurd(self):
        klok = {"nu": 1000.0}
        lamp, opgevangen = self._lamp(klok)
        lamp.zet("groen")
        klok["nu"] = 1200.0  # ruim over de hartslag: de lamp is allang terug op uit
        self.assertEqual(lamp.toont(), "uit")
        lamp.tik()
        kleuren = [lees_opdracht(o)["kleur"] for o in opgevangen]
        self.assertEqual(kleuren, ["groen", "uit", "groen"])

    def test_bereikbaar_tegen_de_nagebouwde_lamp(self):
        with SocketOpvang() as opvang:
            uitkomst = signalering.bereikbaar("127.0.0.1", opvang.poort)
        self.assertTrue(uitkomst["bereikbaar"])
        self.assertIn("bewijst niet", uitkomst["tekst"])

    def test_bereikbaar_meldt_eerlijk_als_de_lamp_niet_antwoordt(self):
        uitkomst = signalering.bereikbaar("127.0.0.1", vrije_poort(), timeout=1)
        self.assertFalse(uitkomst["bereikbaar"])
        self.assertIn("antwoordt niet", uitkomst["tekst"])


# --------------------------------------------------------------------------
# De optietabel en de beschrijving
# --------------------------------------------------------------------------


class OptiesTest(unittest.TestCase):
    def test_de_drie_opties_staan_er_met_hun_nummer(self):
        self.assertEqual([r[0] for r in signalering.OPTIES], [168, 170, 286])

    def test_elke_optie_noemt_een_functie_die_echt_bestaat(self):
        for nummer, titel, functie in signalering.OPTIES:
            with self.subTest(optie=nummer):
                self.assertTrue(titel.strip())
                self.assertTrue(hasattr(signalering, functie),
                                f"optie {nummer} wijst naar '{functie}', dat niet bestaat")

    def test_optie_op_nummer_geeft_de_rij(self):
        self.assertEqual(signalering.optie(168)[2], "stuur_pushmelding")
        with self.assertRaises(KeyError):
            signalering.optie(999)

    def test_beschrijf_noemt_de_opties_en_de_kleuren(self):
        tekst = signalering.beschrijf()
        self.assertIn("168", tekst)
        self.assertIn("170", tekst)
        self.assertIn("286", tekst)
        self.assertIn("storing -> rood", tekst)
        self.assertIn(signalering.LAMP_TEKEN, tekst)


if __name__ == "__main__":
    unittest.main()
