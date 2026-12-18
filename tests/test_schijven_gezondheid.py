"""Tests voor groep DH (3000-boek 2181-2200): schijven en gezondheid.

Elke functie wordt getoetst op echte tijdelijke bestanden (``tempfile``) en op een
vervangende schijflezer, zodat de regels zelf getoetst worden zonder de schijven van
de computer aan te raken. Waar een functie niets kan bepalen (geen temperatuur, één
meetpunt, geen verwachte snelheid, een lege bron) hoort de uitkomst "niet vast te
stellen" te zijn met een reden — nooit een gegokte waarde. Dat wordt per functie
nagegaan.

De proefgegevens worden altijd met ``json.dumps`` geschreven, nooit met een f-string
waarin een pad staat: op Windows zijn backslashes in JSON een stuurteken en dan leest
de functie niets.
"""
from __future__ import annotations

import json
import tempfile
import unittest
from pathlib import Path

from opslag import schijven_gezondheid as sg


def lezer_met(**waarden):
    """Een vervangende schijflezer met vaste cijfers, aan te vullen per test."""
    def lezer(_pad=None, **_extra):
        stand = {"bekend": True, "gezondheid": "Healthy", "temperatuur_c": 35.0,
                 "slijtage_procent": 5.0, "draaiuren": 1000.0, "leesfouten": 0.0,
                 "schrijffouten": 0.0, "model": "TestSSD", "pad": str(_pad)}
        stand.update(waarden)
        return stand

    return lezer


def onbekende_lezer(*_a, **_k):
    return {"bekend": False, "note": "geen opslaggegevens beschikbaar"}


def vaste_meting(lezen=500.0, schrijven=400.0, bytes_=1024):
    """Een vervangende snelheidsmeting met vaste waarden."""
    def meting(_map, **_extra):
        return {"map": str(_map), "bytes": bytes_, "schrijven_mbps": schrijven,
                "lezen_mbps": lezen, "controlesom": "abc", "opgeruimd": True}

    return meting


class Basis(unittest.TestCase):
    def test_optietabel_dekt_2181_tot_2200(self):
        nummers = [n for n, _t, _f in sg.OPTIES]
        self.assertEqual(nummers, list(range(2181, 2201)))
        self.assertEqual(len(sg.OPTIES), 20)

    def test_elke_optie_heeft_een_bestaande_functie(self):
        for rij in sg.tabel():
            self.assertTrue(rij["beschikbaar"], rij["functienaam"])

    def test_nog_na_te_gaan_heeft_altijd_een_reden(self):
        self.assertTrue(sg.NOG_NA_TE_GAAN)
        for punt in sg.NOG_NA_TE_GAAN:
            self.assertTrue(punt["onderwerp"])
            self.assertTrue(punt["waarom"])

    def test_vindbaar_in_opslag(self):
        import opslag
        self.assertTrue(hasattr(opslag, "schijven_gezondheid"))


class GezondheidTests(unittest.TestCase):
    def test_2181_gezonde_schijf_met_resterend_procent(self):
        uit = sg.gezondheid_ssds_meten(["/mnt/a"], lezer=lezer_met(slijtage_procent=10.0))
        self.assertEqual(uit["nummer"], 2181)
        self.assertEqual(uit["status"], "goed")
        self.assertEqual(uit["schijven"][0]["resterend_procent"], 90.0)

    def test_2181_onbekende_schijf_meldt_reden(self):
        uit = sg.gezondheid_ssds_meten(["/mnt/a"], lezer=onbekende_lezer)
        self.assertEqual(uit["status"], "niet vast te stellen")
        self.assertTrue(uit["reden"])

    def test_2181_niet_gezonde_schijf_geeft_waarschuwing(self):
        uit = sg.gezondheid_ssds_meten(["/mnt/a"], lezer=lezer_met(gezondheid="Warning"))
        self.assertEqual(uit["status"], "waarschuwing")


class TemperatuurTests(unittest.TestCase):
    def test_2182_koel_blijft_goed(self):
        uit = sg.schijftemperatuur_bewaken(["/mnt/a"], lezer=lezer_met(temperatuur_c=40.0),
                                           grens=60.0)
        self.assertEqual(uit["status"], "goed")

    def test_2182_warm_geeft_waarschuwing(self):
        uit = sg.schijftemperatuur_bewaken(["/mnt/a"], lezer=lezer_met(temperatuur_c=68.0),
                                           grens=60.0)
        self.assertEqual(uit["status"], "waarschuwing")
        self.assertIn("/mnt/a", uit["te_warm"])

    def test_2182_zonder_temperatuur_niet_vast_te_stellen(self):
        uit = sg.schijftemperatuur_bewaken(["/mnt/a"], lezer=lezer_met(temperatuur_c=None))
        self.assertEqual(uit["status"], "niet vast te stellen")


class GebruikTests(unittest.TestCase):
    def test_2183_toont_draaiuren_en_laat_leesvolume_leeg(self):
        uit = sg.uren_en_leesvolume_tonen(["/mnt/a"], lezer=lezer_met(draaiuren=2000.0))
        self.assertEqual(uit["status"], "goed")
        self.assertEqual(uit["schijven"][0]["draaiuren"], 2000.0)
        self.assertIsNone(uit["schijven"][0]["leesvolume_bytes"])

    def test_2183_zonder_draaiuren_niet_vast_te_stellen(self):
        uit = sg.uren_en_leesvolume_tonen(["/mnt/a"], lezer=lezer_met(draaiuren=None))
        self.assertEqual(uit["status"], "niet vast te stellen")

    def test_2184_telt_geschreven_volume_op(self):
        with tempfile.TemporaryDirectory() as tmp:
            journaal = Path(tmp) / "volume.jsonl"
            sg.geschreven_volume_per_schijf("/mnt/a", 1000, journaal_pad=journaal)
            uit = sg.geschreven_volume_per_schijf("/mnt/a", 500, journaal_pad=journaal)
            self.assertEqual(uit["status"], "bijgehouden")
            self.assertEqual(uit["totaal_bytes"], 1500)

    def test_2184_weigert_negatief_volume(self):
        with tempfile.TemporaryDirectory() as tmp:
            journaal = Path(tmp) / "volume.jsonl"
            uit = sg.geschreven_volume_per_schijf("/mnt/a", -1, journaal_pad=journaal)
            self.assertEqual(uit["status"], "geweigerd")
            self.assertFalse(journaal.exists())


class VoorspelTests(unittest.TestCase):
    _punten = [
        {"moment": "2026-01-01T00:00:00", "slijtage_procent": 10.0},
        {"moment": "2026-01-11T00:00:00", "slijtage_procent": 20.0},
    ]

    def test_2185_voorspelt_vervangingsdatum(self):
        uit = sg.slijtage_voorspellen(self._punten, grens=80.0)
        self.assertEqual(uit["status"], "voorspeld")
        self.assertAlmostEqual(uit["meetsnelheid_per_dag"], 1.0, places=3)
        self.assertEqual(uit["voorspeld_datum"], "2026-03-12")

    def test_2185_een_meting_is_niet_vast_te_stellen(self):
        uit = sg.slijtage_voorspellen(self._punten[:1])
        self.assertEqual(uit["status"], "niet vast te stellen")

    def test_2185_stilstaande_slijtage_geeft_geen_toename(self):
        punten = [{"moment": "2026-01-01T00:00:00", "slijtage_procent": 20.0},
                  {"moment": "2026-01-11T00:00:00", "slijtage_procent": 10.0}]
        uit = sg.slijtage_voorspellen(punten)
        self.assertEqual(uit["status"], "geen toename")

    def test_2186_schat_resterende_levensduur(self):
        uit = sg.voorspelde_levensduur(self._punten, grens=80.0)
        self.assertEqual(uit["status"], "geschat")
        self.assertAlmostEqual(uit["resterende_dagen"], 60.0, places=1)

    def test_2186_een_meting_is_niet_vast_te_stellen(self):
        uit = sg.voorspelde_levensduur(self._punten[:1])
        self.assertEqual(uit["status"], "niet vast te stellen")


class WaarschuwingEnPlanningTests(unittest.TestCase):
    def _stand(self, **waarden):
        return dict(lezer_met(**waarden)())

    def test_2187_gezonde_schijf_geen_waarschuwing(self):
        uit = sg.waarschuwing_bij_einde_leven(self._stand())
        self.assertEqual(uit["status"], "goed")

    def test_2187_versleten_schijf_waarschuwt(self):
        uit = sg.waarschuwing_bij_einde_leven(self._stand(slijtage_procent=97.0))
        self.assertEqual(uit["status"], "waarschuwing")
        self.assertEqual(uit["advies"], "nu")

    def test_2187_neemt_voorspeld_moment_mee(self):
        voorspelling = {"voorspeld_datum": "2026-03-12"}
        uit = sg.waarschuwing_bij_einde_leven(self._stand(slijtage_procent=85.0),
                                              voorspelling=voorspelling)
        self.assertIn("2026-03-12", uit["melding"])

    def test_2188_versleten_schijf_moet_nu(self):
        uit = sg.schijfvervanging_plannen(self._stand(slijtage_procent=97.0))
        self.assertEqual(uit["status"], "nu")

    def test_2188_binnenkort_wordt_gepland(self):
        uit = sg.schijfvervanging_plannen(self._stand(slijtage_procent=85.0))
        self.assertEqual(uit["status"], "plannen")
        self.assertIn("dagen", uit["moment"])

    def test_2188_gezonde_schijf_geen_aanleiding(self):
        uit = sg.schijfvervanging_plannen(self._stand())
        self.assertEqual(uit["status"], "geen_aanleiding")


class RuimteTests(unittest.TestCase):
    def test_2189_ruim_genoeg_blijft_goed(self):
        ruimte = lambda _pad: (1000, 500, 500)
        uit = sg.beschikbare_ruimte_per_schijf(["/mnt/a"], ruimte=ruimte,
                                               waarschuw_bij_procent=90.0)
        self.assertEqual(uit["status"], "goed")

    def test_2189_bijna_vol_waarschuwt(self):
        ruimte = lambda _pad: (1000, 950, 50)
        uit = sg.beschikbare_ruimte_per_schijf(["/mnt/a"], ruimte=ruimte,
                                               waarschuw_bij_procent=90.0)
        self.assertEqual(uit["status"], "waarschuwing")
        self.assertIn("/mnt/a", uit["te_vol"])

    def test_2190_gemiddelde_per_draaidag(self):
        uit = sg.groei_per_draaidag_bewaken([{"dag": "2026-01-01", "bytes": 100},
                                             {"dag": "2026-01-02", "bytes": 200}])
        self.assertEqual(uit["status"], "gemeten")
        self.assertEqual(uit["gemiddelde_bytes"], 150)

    def test_2190_zonder_dagen_niet_vast_te_stellen(self):
        uit = sg.groei_per_draaidag_bewaken([])
        self.assertEqual(uit["status"], "niet vast te stellen")

    def test_2191_verdeelt_naar_vrije_ruimte(self):
        schijven = [{"naam": "a", "vrij_bytes": 1000}, {"naam": "b", "vrij_bytes": 1000}]
        uit = sg.belasting_verdelen_over_schijven(schijven, 1200)
        self.assertEqual(uit["status"], "verdeeld")
        self.assertEqual(sum(uit["verdeling"].values()), 1200)
        for schijf in schijven:
            self.assertLessEqual(uit["verdeling"][schijf["naam"]], schijf["vrij_bytes"])

    def test_2191_te_weinig_ruimte_is_afwijking(self):
        schijven = [{"naam": "a", "vrij_bytes": 100}]
        uit = sg.belasting_verdelen_over_schijven(schijven, 5000)
        self.assertEqual(uit["status"], "afwijking")


class PaarEnOverzichtTests(unittest.TestCase):
    def _bron(self, root: Path) -> Path:
        bron = root / "card"
        bron.mkdir()
        (bron / "clip1.mov").write_bytes(b"beeld" * 100)
        (bron / "clip2.mov").write_bytes(b"geluid" * 50)
        return bron

    def test_2192_compleet_paar(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            bron = self._bron(root)
            a, b = root / "a", root / "b"
            for doel in (a, b):
                doel.mkdir()
                for pad in bron.iterdir():
                    (doel / pad.name).write_bytes(pad.read_bytes())
            uit = sg.twee_schijven_als_paar(bron, a, b)
            self.assertEqual(uit["status"], "goed")
            self.assertTrue(uit["compleet"])

    def test_2192_ontbrekend_bestand_op_een_schijf(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            bron = self._bron(root)
            a, b = root / "a", root / "b"
            for doel in (a, b):
                doel.mkdir()
            (a / "clip1.mov").write_bytes((bron / "clip1.mov").read_bytes())
            (a / "clip2.mov").write_bytes((bron / "clip2.mov").read_bytes())
            (b / "clip1.mov").write_bytes((bron / "clip1.mov").read_bytes())
            uit = sg.twee_schijven_als_paar(bron, a, b)
            self.assertEqual(uit["status"], "afwijking")
            self.assertIn("clip2.mov", uit["paar"]["B"]["ontbreekt"])

    def test_2192_lege_bron_niet_vast_te_stellen(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            bron = root / "card"
            bron.mkdir()
            a, b = root / "a", root / "b"
            a.mkdir()
            b.mkdir()
            uit = sg.twee_schijven_als_paar(bron, a, b)
            self.assertEqual(uit["status"], "niet vast te stellen")

    def test_2193_overzicht_met_gezonde_schijven(self):
        uit = sg.schijfstatus_in_een_overzicht(["/mnt/a", "/mnt/b"], lezer=lezer_met())
        self.assertEqual(uit["status"], "goed")
        self.assertEqual(len(uit["schijven"]), 2)

    def test_2193_zonder_schijven_niet_vast_te_stellen(self):
        uit = sg.schijfstatus_in_een_overzicht([], lezer=lezer_met())
        self.assertEqual(uit["status"], "niet vast te stellen")


class SnelheidTests(unittest.TestCase):
    def test_2194_meet_leessnelheid(self):
        with tempfile.TemporaryDirectory() as tmp:
            uit = sg.leessnelheid_testen(tmp, meting=vaste_meting(lezen=520.0))
            self.assertEqual(uit["status"], "gemeten")
            self.assertEqual(uit["lezen_mbps"], 520.0)

    def test_2194_ontbrekende_map_niet_vast_te_stellen(self):
        uit = sg.leessnelheid_testen("/bestaat/niet", meting=vaste_meting())
        self.assertEqual(uit["status"], "niet vast te stellen")

    def test_2195_meet_schrijfsnelheid(self):
        with tempfile.TemporaryDirectory() as tmp:
            uit = sg.schrijfsnelheid_testen(tmp, meting=vaste_meting(schrijven=333.0))
            self.assertEqual(uit["status"], "gemeten")
            self.assertEqual(uit["schrijven_mbps"], 333.0)

    def test_2199_onder_verwachting_waarschuwt(self):
        with tempfile.TemporaryDirectory() as tmp:
            uit = sg.kabel_en_poort_controleren(tmp, verwachte_mbps=500.0,
                                                meting=vaste_meting(lezen=100.0))
            self.assertEqual(uit["status"], "waarschuwing")
            self.assertTrue(uit["traag"])

    def test_2199_zonder_verwachting_niet_vast_te_stellen(self):
        with tempfile.TemporaryDirectory() as tmp:
            uit = sg.kabel_en_poort_controleren(tmp, meting=vaste_meting())
            self.assertEqual(uit["status"], "niet vast te stellen")


class StoringEnWisselTests(unittest.TestCase):
    _regels = [
        {"doel": "/mnt/a", "bestand": "clip1.mov", "status": "klaar",
         "bron_bytes": 10, "gekopieerd": 10},
        {"doel": "/mnt/b", "bestand": "clip2.mov", "status": "bezig",
         "bron_bytes": 20, "gekopieerd": 5},
    ]

    def test_2196_meldt_losgeraakte_schijf(self):
        uit = sg.schijf_losgeraakt_melden(self._regels, aanwezige_schijven=["/mnt/a"])
        self.assertEqual(uit["status"], "waarschuwing")
        self.assertIn("/mnt/b", uit["losgeraakt"])

    def test_2196_zonder_schijvenlijst_niet_vast_te_stellen(self):
        uit = sg.schijf_losgeraakt_melden(self._regels, aanwezige_schijven=None)
        self.assertEqual(uit["status"], "niet vast te stellen")

    def test_2197_herstelplan_bij_schijfverlies(self):
        uit = sg.herstel_na_schijfverlies(self._regels, aanwezige_schijven=["/mnt/a"])
        self.assertEqual(uit["status"], "herstelplan")
        self.assertTrue(uit["stappen"])
        self.assertIn("/mnt/b", uit["plan"]["losgeraakt"])

    def test_2197_zonder_tussenstand(self):
        with tempfile.TemporaryDirectory() as tmp:
            uit = sg.herstel_na_schijfverlies(Path(tmp) / "weg.jsonl")
            self.assertEqual(uit["status"], "geen_tussenstand")

    def test_2198_identieke_schijven(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            a, b = root / "a", root / "b"
            for doel in (a, b):
                doel.mkdir()
                (doel / "clip.mov").write_bytes(b"beeld" * 30)
            uit = sg.twee_schijven_vergelijken(a, b)
            self.assertEqual(uit["status"], "goed")
            self.assertTrue(uit["gelijk"])

    def test_2198_verschillende_schijven(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            a, b = root / "a", root / "b"
            a.mkdir()
            b.mkdir()
            (a / "clip.mov").write_bytes(b"beeld" * 30)
            (b / "clip.mov").write_bytes(b"ander" * 30)
            uit = sg.twee_schijven_vergelijken(a, b)
            self.assertEqual(uit["status"], "afwijking")
            self.assertIn("clip.mov", uit["wijkt_af"])

    def test_2198_ontbrekende_map_niet_vast_te_stellen(self):
        with tempfile.TemporaryDirectory() as tmp:
            uit = sg.twee_schijven_vergelijken(tmp, Path(tmp) / "weg")
            self.assertEqual(uit["status"], "niet vast te stellen")

    def test_2200_registreert_wissel(self):
        with tempfile.TemporaryDirectory() as tmp:
            logboek = Path(tmp) / "wissel.jsonl"
            uit = sg.schijfwissel_registreren("SSD-01", "volgelopen", logboek_pad=logboek,
                                              vervanger="SSD-02")
            self.assertEqual(uit["status"], "geregistreerd")
            regels = [json.loads(r) for r in logboek.read_text(encoding="utf-8").splitlines()]
            self.assertEqual(regels[0]["schijf"], "SSD-01")
            self.assertEqual(regels[0]["vervanger"], "SSD-02")

    def test_2200_weigert_zonder_reden(self):
        with tempfile.TemporaryDirectory() as tmp:
            logboek = Path(tmp) / "wissel.jsonl"
            uit = sg.schijfwissel_registreren("SSD-01", "  ", logboek_pad=logboek)
            self.assertEqual(uit["status"], "geweigerd")
            self.assertFalse(logboek.exists())


if __name__ == "__main__":
    unittest.main()
