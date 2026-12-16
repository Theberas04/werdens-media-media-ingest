"""Tests voor de module `apparatuur` (500-boek 235, 285, 310).

De test voor optie 310 draait tegen een nagebouwde HTTP-server op de eigen machine
(loopback), zodat de functie die het manifest echt ophaalt ook echt getoetst wordt.
Er is geen verbinding naar buiten nodig; een poort zonder server toetst het geval
'geen verbinding'.
"""
from __future__ import annotations

import http.server
import json
import tempfile
import threading
import unittest
from datetime import datetime, timedelta
from pathlib import Path

from doorgifte import apparatuur
#: Het manifest dat de nagebouwde server teruggeeft; tests kunnen dit aanpassen.
MANIFEST = {
    "kanalen": {
        "stabiel": {"versie": "2.5.0", "adres": "https://voorbeeld.test/stabiel/2.5.0.bin"},
        "test": {"versie": "2.6.0", "adres": "https://voorbeeld.test/test/2.6.0.bin"},
    },
    "gegenereerd": "2026-12-16T08:00:00",
}


class _ManiestHandler(http.server.BaseHTTPRequestHandler):
    """Een klein HTTP-servertje dat het manifest of kapotte JSON teruggeeft."""

    def do_GET(self) -> None:  # noqa: N802 (naam hoort zo bij de standaardbibliotheek)
        if self.path == "/manifest.json":
            inhoud = json.dumps(MANIFEST).encode("utf-8")
            self._stuur(200, inhoud)
        elif self.path == "/kapot.json":
            self._stuur(200, b"{dit is niet echt json")
        else:
            self._stuur(404, b"niet gevonden")

    def _stuur(self, code: int, inhoud: bytes) -> None:
        self.send_response(code)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(inhoud)))
        self.end_headers()
        self.wfile.write(inhoud)

    def log_message(self, *args) -> None:  # stil blijven tijdens de tests
        return


class LabelprinterTest(unittest.TestCase):
    def setUp(self) -> None:
        self.gegevens = {
            "kaart_id": "KAART-0007",
            "productie": "Werdens Media",
            "datum": "2026-12-16",
            "controlesom": "a1b2c3d4",
            "aantal_bestanden": 42,
        }

    def test_zpl_bevat_de_labeltekst(self) -> None:
        opdracht = apparatuur.maak_zpl(self.gegevens)
        self.assertIsInstance(opdracht, bytes)
        self.assertIn(b"^XA", opdracht)
        self.assertIn(b"^XZ", opdracht)
        self.assertIn(b"Kaart: KAART-0007", opdracht)
        self.assertIn(b"Bestanden: 42", opdracht)

    def test_escpos_bevat_de_labeltekst(self) -> None:
        opdracht = apparatuur.maak_escpos(self.gegevens)
        self.assertIn(b"KAART-0007", opdracht)
        self.assertIn(b"Controle: a1b2c3d4", opdracht)

    def test_de_twee_talen_verschillen_van_elkaar(self) -> None:
        self.assertNotEqual(apparatuur.maak_zpl(self.gegevens),
                            apparatuur.maak_escpos(self.gegevens))

    def test_te_lang_veld_wordt_afgekapt_en_break_niets(self) -> None:
        lang = dict(self.gegevens, kaart_id="X" * 100)
        opdracht = apparatuur.maak_zpl(lang)
        self.assertIn(b"^XZ", opdracht)  # de opdracht is nog heel
        self.assertNotIn(b"X" * (apparatuur.KAART_ID_LENGTE + 1), opdracht)
        self.assertIn(b"X" * apparatuur.KAART_ID_LENGTE, opdracht)

    def test_een_veld_met_stuurtekens_break_de_opdracht_niet(self) -> None:
        gevaarlijk = dict(self.gegevens, productie="a^b~c\nd")
        opdracht = apparatuur.maak_zpl(gevaarlijk)
        self.assertEqual(opdracht.count(b"^FS"), 5)  # precies vijf velden, niet meer

    def test_onbekende_taal_wordt_geweigerd(self) -> None:
        with self.assertRaises(ValueError):
            apparatuur.maak_label(self.gegevens, taal="pdf")

    def test_proefdruk_naar_bestand_zet_echte_bytes_op_schijf(self) -> None:
        with tempfile.TemporaryDirectory() as map_:
            pad = Path(map_) / "proef" / "label.zpl"
            uit = apparatuur.stuur_label(self.gegevens, pad)
            self.assertEqual(uit["transport"], "bestand")
            self.assertTrue(pad.is_file())
            gelezen = pad.read_bytes()
            self.assertEqual(gelezen, apparatuur.maak_zpl(self.gegevens))
            self.assertIn(b"KAART-0007", gelezen)
            self.assertEqual(uit["bytes"], len(gelezen))

    def test_stuur_label_naar_een_aanroepbare_poort(self) -> None:
        opgevangen = []

        def poort(bytes_: bytes) -> str:
            opgevangen.append(bytes_)
            return "naar de printer geschreven"

        uit = apparatuur.stuur_label(self.gegevens, poort, taal="escpos")
        self.assertEqual(uit["transport"], "poort")
        self.assertEqual(len(opgevangen), 1)
        self.assertEqual(opgevangen[0], apparatuur.maak_escpos(self.gegevens))
        self.assertIn(b"KAART-0007", opgevangen[0])


class UpdateTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.server = http.server.HTTPServer(("127.0.0.1", 0), _ManiestHandler)
        cls.thread = threading.Thread(target=cls.server.serve_forever, daemon=True)
        cls.thread.start()
        cls.basis = f"http://127.0.0.1:{cls.server.server_address[1]}"

    @classmethod
    def tearDownClass(cls) -> None:
        cls.server.shutdown()
        cls.server.server_close()

    def test_haalt_het_manifest_echt_op(self) -> None:
        uit = apparatuur.haal_manifest(f"{self.basis}/manifest.json")
        self.assertTrue(uit["gelukt"])
        self.assertEqual(uit["manifest"]["kanalen"]["stabiel"]["versie"], "2.5.0")

    def test_nieuwere_versie_wordt_gezien(self) -> None:
        uit = apparatuur.vergelijk_update(MANIFEST, "stabiel", "2.4.0")
        self.assertEqual(uit["vergelijking"], "nieuwer")
        self.assertEqual(uit["laatste"], "2.5.0")

    def test_gelijke_versie_meldt_dat_u_bij_bent(self) -> None:
        uit = apparatuur.vergelijk_update(MANIFEST, "stabiel", "2.5.0")
        self.assertEqual(uit["vergelijking"], "gelijk")

    def test_oudere_versie_in_het_manifest(self) -> None:
        uit = apparatuur.vergelijk_update(MANIFEST, "stabiel", "2.6.0")
        self.assertEqual(uit["vergelijking"], "ouder")

    def test_onbekend_kanaal_geeft_een_eerlijke_melding(self) -> None:
        uit = apparatuur.vergelijk_update(MANIFEST, "beta", "1.0.0")
        self.assertEqual(uit["vergelijking"], "niet_te_vergelijken")
        self.assertIn("stabiel", uit["bekend"])
        self.assertIn("beta", uit["tekst"])

    def test_geen_verbinding_geeft_geen_gok(self) -> None:
        uit = apparatuur.haal_manifest("http://127.0.0.1:1/manifest.json", timeout=1.0)
        self.assertFalse(uit["gelukt"])
        self.assertIsNone(uit["manifest"])
        self.assertIn("Geen verbinding", uit["tekst"])

    def test_kapotte_json_geeft_geen_gok(self) -> None:
        uit = apparatuur.haal_manifest(f"{self.basis}/kapot.json")
        self.assertFalse(uit["gelukt"])
        self.assertIsNone(uit["manifest"])
        self.assertIn("geen leesbare JSON", uit["tekst"])

    def test_controleer_update_doet_ophalen_en_vergelijken(self) -> None:
        uit = apparatuur.controleer_update(f"{self.basis}/manifest.json", "2.4.0", "stabiel")
        self.assertTrue(uit["gelukt"])
        self.assertEqual(uit["vergelijking"], "nieuwer")

    def test_bewaart_het_manifest_alleen_in_de_opgegeven_map(self) -> None:
        with tempfile.TemporaryDirectory() as map_:
            uit = apparatuur.controleer_update(f"{self.basis}/manifest.json", "2.4.0",
                                               "stabiel", bewaarmap=map_)
            self.assertEqual(uit["bewaard"], str(Path(map_) / "updatemaniest.json"))
            self.assertTrue(Path(uit["bewaard"]).is_file())
            # buiten de opgegeven map is niets neergezet
            self.assertEqual([p.name for p in Path(map_).iterdir()], ["updatemaniest.json"])

    def test_zonder_bewaarmap_wordt_er_niets_geschreven(self) -> None:
        uit = apparatuur.controleer_update(f"{self.basis}/manifest.json", "2.4.0")
        self.assertIsNone(uit["bewaard"])


class HerstartTest(unittest.TestCase):
    def test_de_wachttijd_verdubbelt_met_een_maximum(self) -> None:
        beleid = apparatuur.nieuw_beleid(basis_seconden=10, max_seconden=50, max_pogingen=9)
        gezien = []
        for _ in range(6):
            gezien.append(apparatuur.wachttijd(beleid))
            apparatuur.registreer_poging(beleid, datetime(2026, 12, 16, 12, 0))
        self.assertEqual(gezien, [10, 20, 40, 50, 50, 50])

    def test_volgende_poging_gebruikt_het_meegegeven_tijdstip(self) -> None:
        beleid = apparatuur.nieuw_beleid(basis_seconden=30, max_seconden=3600, max_pogingen=5)
        nu = datetime(2026, 12, 16, 12, 0, 0)
        uit = apparatuur.volgende_poging(beleid, nu)
        self.assertFalse(uit["klaar"])
        self.assertEqual(uit["moment"], nu + timedelta(seconds=30))
        self.assertEqual(uit["pogingen"], 1)

    def test_na_het_maximum_wordt_niet_meer_herstart(self) -> None:
        beleid = apparatuur.nieuw_beleid(basis_seconden=5, max_seconden=60, max_pogingen=3)
        nu = datetime(2026, 12, 16, 12, 0, 0)
        for stap in range(3):
            self.assertTrue(apparatuur.moet_doorgaan(beleid))
            uit = apparatuur.volgende_poging(beleid, nu)
            nu = uit["moment"]
            apparatuur.registreer_poging(beleid, nu)
        self.assertFalse(apparatuur.moet_doorgaan(beleid))
        klaar = apparatuur.volgende_poging(beleid, nu)
        self.assertTrue(klaar["klaar"])
        self.assertIsNone(klaar["moment"])
        self.assertIn("maximum", klaar["tekst"])

    def test_het_hele_verloop_past_in_een_tel(self) -> None:
        """Het verloop van een half uur wordt met tijdstippen doorgelopen, niet met wachten."""
        beleid = apparatuur.nieuw_beleid(basis_seconden=60, max_seconden=600, max_pogingen=4)
        nu = datetime(2026, 12, 16, 0, 0, 0)
        momenten = []
        while apparatuur.moet_doorgaan(beleid):
            uit = apparatuur.volgende_poging(beleid, nu)
            momenten.append(uit["moment"])
            nu = uit["moment"]
            apparatuur.registreer_poging(beleid, nu)
        self.assertEqual(len(momenten), 4)
        self.assertEqual(momenten[0] - datetime(2026, 12, 16, 0, 0, 0), timedelta(seconds=60))
        self.assertTrue(all(b >= a for a, b in zip(momenten, momenten[1:])))

    def test_bewaren_en_teruglezen_overleeft_een_herstart(self) -> None:
        with tempfile.TemporaryDirectory() as map_:
            pad = Path(map_) / "toestand.json"
            beleid = apparatuur.nieuw_beleid(basis_seconden=15, max_seconden=240, max_pogingen=5)
            apparatuur.registreer_poging(beleid, datetime(2026, 12, 16, 12, 0, 0))
            apparatuur.registreer_poging(beleid, datetime(2026, 12, 16, 12, 1, 0))
            apparatuur.bewaar_beleid(beleid, pad)
            terug = apparatuur.laad_beleid(pad)
            self.assertEqual(terug["pogingen"], 2)
            self.assertEqual(terug["laatste_poging"], "2026-12-16T12:01:00")
            # de volgende wachttijd gaat verder waar hij gebleven was
            self.assertEqual(apparatuur.wachttijd(terug), apparatuur.wachttijd(beleid))

    def test_laad_beleid_valt_terug_op_een_vers_beleid(self) -> None:
        with tempfile.TemporaryDirectory() as map_:
            vers = apparatuur.laad_beleid(Path(map_) / "bestaat-niet.json")
            self.assertEqual(vers["pogingen"], 0)
            kapot = Path(map_) / "kapot.json"
            kapot.write_text("{niet echt json", encoding="utf-8")
            self.assertEqual(apparatuur.laad_beleid(kapot)["pogingen"], 0)

    def test_beleid_weigert_onmogelijke_getallen(self) -> None:
        with self.assertRaises(ValueError):
            apparatuur.nieuw_beleid(basis_seconden=0)
        with self.assertRaises(ValueError):
            apparatuur.nieuw_beleid(max_pogingen=0)


class TabelTest(unittest.TestCase):
    def test_opties_tabel_noemt_de_drie_functies(self) -> None:
        nummers = {rij["nummer"] for rij in apparatuur.tabel()}
        self.assertEqual(nummers, {235, 285, 310})
        functies = {rij["functie"] for rij in apparatuur.tabel()}
        self.assertIn("stuur_label", functies)
        self.assertIn("controleer_update", functies)
        self.assertIn("volgende_poging", functies)

    def test_beschrijf_noemt_de_optie_nummers(self) -> None:
        tekst = apparatuur.beschrijf()
        for nummer in ("235", "285", "310"):
            self.assertIn(nummer, tekst)
        self.assertIn("Labelprinter", tekst)

    def test_beschrijf_functies_bestaan_echt(self) -> None:
        for _, _, functienaam in apparatuur.OPTIES:
            self.assertTrue(callable(getattr(apparatuur, functienaam)),
                            f"{functienaam} hoort een echte functie te zijn")


if __name__ == "__main__":
    unittest.main()
