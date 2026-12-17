"""Toetsen op het meldpunt: de koffer meldt zich in de studio en het dashboard leest dat.

Het hart van deze toetsen is de echte weg: een meldpunt dat op een poort staat, een koffer die zijn
status erheen stuurt, en de stand die daarna in de bewaarmap staat. Daarnaast wordt de eerlijke grens
getoetst: een bericht zonder tijdstip is verouderd, een verkeerde sleutel wordt geweigerd, en een
onbereikbaar meldpunt mag de inname nooit laten omvallen.
"""
from __future__ import annotations

import json
import socket
import tempfile
import time
import unittest
import urllib.error
import urllib.request
from datetime import datetime, timedelta, timezone
from pathlib import Path

from applicatie.kofferstatus import Hartslag, bouw_status, lees_status, schrijf_status
from applicatie.koffermeldpunt import (
    MELDPUNT_POORT,
    Meldpunt,
    lees_meldpunt,
    meld_status,
    meld_url,
    ontvang_status,
)


def _vrije_poort() -> int:
    with socket.socket() as doos:
        doos.bind(("127.0.0.1", 0))
        return doos.getsockname()[1]


class MeldadresTest(unittest.TestCase):
    def test_kaal_adres_krijgt_poort_en_meldpad(self):
        self.assertEqual(meld_url("192.168.1.10"), f"http://192.168.1.10:{MELDPUNT_POORT}/meld")
        self.assertEqual(meld_url("192.168.1.10:9000"), "http://192.168.1.10:9000/meld")
        self.assertEqual(meld_url("https://studio.example:8443"), "https://studio.example:8443/meld")

    def test_een_adres_met_pad_blijft_zoals_het_is(self):
        self.assertEqual(meld_url("http://studio.example/koffer/meld"), "http://studio.example/koffer/meld")

    def test_een_leeg_adres_is_een_fout_met_uitleg(self):
        with self.assertRaises(ValueError):
            meld_url("   ")


class OntvangstTest(unittest.TestCase):
    def setUp(self):
        self.tijdelijk = tempfile.TemporaryDirectory()
        self.map = Path(self.tijdelijk.name)

    def tearDown(self):
        self.tijdelijk.cleanup()

    def test_een_bericht_komt_onder_de_naam_van_de_koffer_te_staan(self):
        uitkomst = ontvang_status(self.map, bouw_status(machine="Koffer-Set A", activiteit="inname"))
        self.assertTrue(uitkomst["aangenomen"])
        self.assertEqual(uitkomst["ontvangen"], json.loads(Path(uitkomst["pad"]).read_text())["ontvangen"])
        regels = lees_meldpunt(self.map)
        self.assertEqual([r["naam"] for r in regels], ["Koffer-Set A"])
        self.assertTrue(regels[0]["gevonden"])

    def test_een_bericht_zonder_machinenaam_wordt_geweigerd(self):
        with self.assertRaises(ValueError) as gevangen:
            ontvang_status(self.map, {"activiteit": "inname"})
        self.assertIn("machinenaam", str(gevangen.exception))
        self.assertEqual(lees_meldpunt(self.map), [])

    def test_ontbrekende_map_is_een_lege_lijst_en_geen_fout(self):
        self.assertEqual(lees_meldpunt(self.map / "bestaat-niet"), [])

    def test_de_leeftijd_komt_van_het_ontvangstmoment(self):
        oud = (datetime.now(timezone.utc) - timedelta(minutes=12)).isoformat(timespec="seconds")
        schrijf_status(self.map / "koffer-a.json",
                       dict(bouw_status(machine="A", nu=datetime.now(timezone.utc)), ontvangen=oud))
        regel = lees_meldpunt(self.map)[0]
        self.assertTrue(regel["verouderd"])
        self.assertIn("12 minuten", regel["reden"])
        self.assertEqual(regel["leeftijd_grondslag"], "ontvangst")

    def test_een_bericht_zonder_tijdstip_is_verouderd_en_zegt_dat(self):
        schrijf_status(self.map / "koffer-b.json", {"machine": "B", "activiteit": "rust"})
        regel = lees_meldpunt(self.map)[0]
        self.assertTrue(regel["verouderd"])
        self.assertIn("geen tijdstip bekend", regel["reden"])

    def test_een_kapot_bestand_levert_een_regel_met_de_reden(self):
        (self.map / "koffer-c.json").write_text("{niet eens json", encoding="utf-8")
        regel = lees_meldpunt(self.map)[0]
        self.assertFalse(regel["gevonden"])
        self.assertIn("onleesbaar", regel["reden"])

    def test_een_half_weggeschreven_bestand_wordt_overgeslagen(self):
        (self.map / "koffer-d.json.4711.1234.deel").write_text("half werk", encoding="utf-8")
        self.assertEqual(lees_meldpunt(self.map), [])


class EchtMeldpuntTest(unittest.TestCase):
    """De hele weg over een echte poort: melden, lezen, en de weigering met sleutel."""

    def setUp(self):
        self.tijdelijk = tempfile.TemporaryDirectory()
        self.map = Path(self.tijdelijk.name) / "meldpunt"

    def tearDown(self):
        self.tijdelijk.cleanup()

    def _start(self, **velden) -> Meldpunt:
        meldpunt = Meldpunt(self.map, poort=0, host="127.0.0.1", **velden).start()
        self.addCleanup(meldpunt.stop)
        return meldpunt

    def test_de_koffer_meldt_zich_en_het_dashboard_leest_het(self):
        meldpunt = self._start()
        uitkomst = meld_status(bouw_status(machine="Koffer-Set A", activiteit="inname",
                                          kaart="CAM-A-001", voortgang={"percent": 42.0}),
                               meldpunt.url)
        self.assertTrue(uitkomst["gemeld"], uitkomst)
        regels = lees_meldpunt(self.map)
        self.assertEqual(len(regels), 1)
        self.assertEqual(regels[0]["status"]["voortgang"]["percent"], 42.0)
        self.assertFalse(regels[0]["verouderd"])

    def test_het_meldpunt_geeft_de_standen_ook_als_json(self):
        meldpunt = self._start()
        meld_status(bouw_status(machine="Koffer-B", activiteit="rust"), meldpunt.url)
        with urllib.request.urlopen(f"http://127.0.0.1:{meldpunt.poort}/koffers", timeout=5) as antwoord:
            inhoud = json.loads(antwoord.read().decode("utf-8"))
        self.assertEqual(inhoud["meldpunt"]["koffers"], 1)
        self.assertEqual(inhoud["regels"][0]["naam"], "Koffer-B")

    def test_de_pagina_noemt_de_koffer_en_ontsnapt_rare_tekens(self):
        meldpunt = self._start()
        meld_status(bouw_status(machine="<script>Kwaad</script>", activiteit="inname"), meldpunt.url)
        with urllib.request.urlopen(f"http://127.0.0.1:{meldpunt.poort}/", timeout=5) as antwoord:
            pagina = antwoord.read().decode("utf-8")
        self.assertIn("&lt;script&gt;", pagina)
        self.assertNotIn("<script>Kwaad", pagina)

    def test_een_onbekend_adres_geeft_404_en_geen_legende_lijst(self):
        meldpunt = self._start()
        with self.assertRaises(urllib.error.HTTPError) as gevangen:
            urllib.request.urlopen(f"http://127.0.0.1:{meldpunt.poort}/onbekend", timeout=5)
        self.assertEqual(gevangen.exception.code, 404)

    def test_een_verkeerde_sleutel_wordt_geweigerd_en_er_wordt_niets_bewaard(self):
        meldpunt = self._start(sleutel="geheim-123")
        fout = meld_status(bouw_status(machine="Koffer-C"), meldpunt.url, sleutel="verkeerd")
        self.assertFalse(fout["gemeld"])
        self.assertIn("sleutel", fout["reden"])
        self.assertEqual(lees_meldpunt(self.map), [])
        goed = meld_status(bouw_status(machine="Koffer-C"), meldpunt.url, sleutel="geheim-123")
        self.assertTrue(goed["gemeld"], goed)

    def test_een_leeg_bericht_wordt_geweigerd(self):
        meldpunt = self._start()
        verzoek = urllib.request.Request(meldpunt.url, data=b"", method="POST")
        with self.assertRaises(urllib.error.HTTPError) as gevangen:
            urllib.request.urlopen(verzoek, timeout=5)
        self.assertEqual(gevangen.exception.code, 400)

    def test_een_onbereikbaar_meldpunt_geeft_reden_en_geen_uitzondering(self):
        uitkomst = meld_status(bouw_status(machine="Koffer-D"), f"http://127.0.0.1:{_vrije_poort()}",
                               timeout=1.0)
        self.assertFalse(uitkomst["gemeld"])
        self.assertIn("niet bereikt", uitkomst["reden"])

    def test_de_hartslag_meldt_en_schrijft_lokaal(self):
        meldpunt = self._start()
        lokaal = Path(self.tijdelijk.name) / "kofferstatus.json"
        hartslag = Hartslag(lokaal, machine="Koffer-Set A", versie="0.9.35", meld_adres=meldpunt.url)
        self.addCleanup(hartslag.stop, nog_een_keer=False)
        hartslag.bijwerken(activiteit="inname", kaart="CAM-A-001", voortgang={"percent": 7.5})
        hartslag.tik()
        self.assertTrue(lees_status(lokaal)["gevonden"])
        regels = lees_meldpunt(self.map)
        self.assertEqual(len(regels), 1)
        self.assertEqual(regels[0]["status"]["voortgang"]["percent"], 7.5)
        self.assertEqual(hartslag.fouten, [])

    def test_een_mislukte_melding_stopt_de_hartslag_niet(self):
        lokaal = Path(self.tijdelijk.name) / "kofferstatus.json"
        hartslag = Hartslag(lokaal, machine="Koffer-Set B",
                            meld_adres=f"http://127.0.0.1:{_vrije_poort()}")
        self.addCleanup(hartslag.stop, nog_een_keer=False)
        uitkomst = hartslag.tik()
        self.assertTrue(lees_status(lokaal)["gevonden"])
        self.assertFalse(uitkomst["gemeld"]["gemeld"])
        self.assertTrue(any("meldpunt" in fout for fout in hartslag.fouten), hartslag.fouten)


class MeldpuntLevenTest(unittest.TestCase):
    def test_de_poort_van_het_meldpunt_loopt_na_het_stoppen_vrij(self):
        with tempfile.TemporaryDirectory() as tijdelijk:
            meldpunt = Meldpunt(Path(tijdelijk) / "m", poort=0, host="127.0.0.1").start()
            poort = meldpunt.poort
            meldpunt.stop()
            time.sleep(0.05)
            with socket.socket() as doos:
                doos.bind(("127.0.0.1", poort))  # mag niet omvallen op "adres in gebruik"


if __name__ == "__main__":
    unittest.main()
