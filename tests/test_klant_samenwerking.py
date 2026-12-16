"""Tests voor groep K (250-boek 172-187): klant, samenwerking en goedkeuring."""
from __future__ import annotations

import tempfile
import unittest
from datetime import datetime
from pathlib import Path

from klant import klant_samenwerking
from klant.klant_samenwerking import Klantgoedkeuring, Klantopmerkingen


class BeginTest(unittest.TestCase):
    def test_optietabel_laat_optie_180_weg(self) -> None:
        nummers = [nummer for nummer, _, _ in klant_samenwerking.OPTIES]
        self.assertEqual(nummers, [172, 173, 174, 175, 176, 177, 178, 179,
                                   181, 182, 183, 184, 185, 186, 187])
        self.assertNotIn(180, nummers)

    def test_elke_functie_in_de_optietabel_bestaat(self) -> None:
        for _, _, functie in klant_samenwerking.OPTIES:
            self.assertTrue(hasattr(klant_samenwerking, functie), functie)

    def test_beschrijf_toont_de_opties(self) -> None:
        tekst = klant_samenwerking.beschrijf()
        self.assertIn("Klantportaal", tekst)
        self.assertIn("Geheimhoudingsbevestiging", tekst)


class KlantportaalTest(unittest.TestCase):
    def setUp(self) -> None:
        self.map = Path(tempfile.mkdtemp())

    def test_portaal_schrijft_een_pagina_met_de_stand(self) -> None:
        pad = klant_samenwerking.klantportaal("RTL", [
            {"naam": "Serie A", "status": "klaar", "kaarten": 4, "bytes": 2 * 1024 ** 4},
            {"naam": "Serie B", "status": "onderweg", "kaarten": 2, "bytes": 1024 ** 4},
        ], self.map / "portaal.html")
        inhoud = pad.read_text(encoding="utf-8")
        self.assertIn("RTL", inhoud)
        self.assertIn("1 van 2", inhoud)
        self.assertIn("Serie A", inhoud)

    def test_portaal_werkt_zonder_internet_of_script(self) -> None:
        pad = klant_samenwerking.klantportaal("X", [{"naam": "P", "status": "klaar"}],
                                              self.map / "p.html")
        inhoud = pad.read_text(encoding="utf-8")
        self.assertNotIn("http", inhoud)
        self.assertNotIn("<script", inhoud)


class GoedkeuringTest(unittest.TestCase):
    def setUp(self) -> None:
        self.map = Path(tempfile.mkdtemp())
        self.register = Klantgoedkeuring(self.map / "goedkeuring.jsonl")

    def test_goedkeuren_wordt_vastgelegd_met_wie_en_wanneer(self) -> None:
        self.register.keur_goed("Serie A", "Tom", wanneer=datetime(2026, 12, 14, 9, 0))
        status = self.register.status("Serie A")
        self.assertTrue(status["goedgekeurd"])
        self.assertEqual(status["wie"], "Tom")
        self.assertIn("2026-12-14", status["wanneer"])

    def test_intrekken_zet_de_stand_terug(self) -> None:
        self.register.keur_goed("Serie A", "Tom", wanneer=datetime(2026, 12, 14))
        self.register.trek_in("Serie A", "Klant", wanneer=datetime(2026, 12, 15),
                              reden="verkeerde versie")
        status = self.register.status("Serie A")
        self.assertFalse(status["goedgekeurd"])
        self.assertEqual(status["aantal"], 2)

    def test_zonder_goedkeuring_zegt_het_register_dat(self) -> None:
        status = self.register.status("Onbekend")
        self.assertFalse(status["goedgekeurd"])
        self.assertIn("nog geen goedkeuring", status["tekst"])

    def test_per_productie_groepeert(self) -> None:
        self.register.keur_goed("A", "Tom", wanneer=datetime(2026, 12, 14))
        self.register.keur_goed("B", "Sanne", wanneer=datetime(2026, 12, 14))
        overzicht = self.register.per_productie()
        self.assertEqual(sorted(overzicht), ["A", "B"])
        self.assertTrue(overzicht["B"]["goedgekeurd"])

    def test_goedkeuringsbewijs_maakt_een_pdf(self) -> None:
        self.register.keur_goed("Serie A", "Tom", wanneer=datetime(2026, 12, 14))
        pad = klant_samenwerking.goedkeuringsbewijs(self.register, "Serie A",
                                                    self.map / "bewijs.pdf", klant="RTL")
        self.assertTrue(pad.is_file())
        self.assertTrue(pad.read_bytes().startswith(b"%PDF"))


class OpmerkingenTest(unittest.TestCase):
    def setUp(self) -> None:
        self.map = Path(tempfile.mkdtemp())
        self.opmerkingen = Klantopmerkingen(self.map / "opmerkingen.jsonl")

    def test_opmerking_per_tijdcode_wordt_teruggevonden(self) -> None:
        self.opmerkingen.noteer("C001", "00:00:10", "iets te donker", "Klant")
        self.opmerkingen.noteer("C001", "00:00:05", "top scène", "Klant")
        gevonden = self.opmerkingen.bij_clip("C001")
        self.assertEqual([r["tekst"] for r in gevonden], ["top scène", "iets te donker"])

    def test_tussen_selecteert_op_tijdvak(self) -> None:
        self.opmerkingen.noteer("C001", "00:00:05", "a", "Klant")
        self.opmerkingen.noteer("C001", "00:00:20", "b", "Klant")
        self.opmerkingen.noteer("C001", "00:00:30", "c", "Klant")
        gekozen = self.opmerkingen.tussen("C001", "00:00:10", "00:00:25")
        self.assertEqual([r["tekst"] for r in gekozen], ["b"])

    def test_tijdcode_met_beelden_rekent_seconden(self) -> None:
        regel = self.opmerkingen.noteer("C002", "00:01:00:12", "let op", "Klant")
        self.assertAlmostEqual(regel["seconden"], 60.48, places=2)

    def test_per_clip_telt_de_opmerkingen(self) -> None:
        self.opmerkingen.noteer("A", "00:00:01", "x", "K")
        self.opmerkingen.noteer("A", "00:00:02", "y", "K")
        self.opmerkingen.noteer("B", "00:00:03", "z", "K")
        self.assertEqual(self.opmerkingen.per_clip(), {"A": 2, "B": 1})


class AfsprakenTest(unittest.TestCase):
    def test_leveringsafspraken_per_klant(self) -> None:
        uit = klant_samenwerking.leveringsafspraken_per_klant([
            {"naam": "RTL", "wijze": "schijf", "doel": "/mnt/rtl", "termijn_dagen": 5},
            {"naam": "NOS", "wijze": "weetikniet", "doel": "x"},
        ])
        self.assertEqual(uit["per_klant"]["RTL"]["geldig"], True)
        self.assertEqual(uit["ongeldig"], ["NOS"])

    def test_voorrang_zet_spoed_vooraan(self) -> None:
        uit = klant_samenwerking.voorrang_per_klant([
            {"naam": "gewoon", "klant": "A", "spoed": False, "aangevraagd": "2026-12-01"},
            {"naam": "spoed", "klant": "B", "spoed": True, "aangevraagd": "2026-12-10"},
            {"naam": "spoed-oud", "klant": "C", "spoed": True, "aangevraagd": "2026-12-02"},
        ])
        self.assertEqual([r["naam"] for r in uit["volgorde"]],
                         ["spoed-oud", "spoed", "gewoon"])

    def test_klantgeschiedenis_telt_per_klant(self) -> None:
        uit = klant_samenwerking.klantgeschiedenis([
            {"klant": "A", "datum": "2026-12-01", "bytes": 100, "kaarten": 1},
            {"klant": "A", "datum": "2026-12-10", "bytes": 300, "kaarten": 3},
            {"klant": "B", "datum": "2026-12-05", "bytes": 50, "kaarten": 1},
        ])
        self.assertEqual(uit["per_klant"]["A"]["aantal"], 2)
        self.assertEqual(uit["per_klant"]["A"]["bytes"], 400)
        self.assertEqual(uit["per_klant"]["A"]["eerste"], "2026-12-01")
        self.assertEqual(uit["per_klant"]["A"]["laatste"], "2026-12-10")

    def test_contactpersonen_meldt_ontbrekende_rol_en_bereikbaarheid(self) -> None:
        uit = klant_samenwerking.contactpersonen("RTL", [
            {"rol": "productie", "naam": "Tom", "bereikbaar": "06-1234"},
            {"rol": "facturatie", "naam": "Sanne"},
        ])
        self.assertEqual(uit["ontbreekt"], ["techniek"])
        self.assertEqual(uit["zonder_bereikbaarheid"], ["Sanne"])
        self.assertFalse(uit["compleet"])


class KostenEnServiceTest(unittest.TestCase):
    def test_kosten_per_productie_gebruikt_de_prijslijst(self) -> None:
        uit = klant_samenwerking.kosten_per_productie([
            {"naam": "A", "terabytes": 1.0, "uren": 2.0},
            {"naam": "B", "terabytes": 0.5},
        ])
        self.assertEqual(len(uit["per_productie"]), 2)
        self.assertGreater(uit["totaal"], 0)
        verwacht = sum(r["totaal"] for r in uit["per_productie"])
        self.assertAlmostEqual(uit["totaal"], verwacht, places=2)

    def test_serviceafspraken_toetst_de_responstijd(self) -> None:
        uit = klant_samenwerking.serviceafspraken_per_klant([
            {"naam": "snel", "responstijd_uren": 8, "aanvraag": "2026-12-01T09:00:00",
             "reactie": "2026-12-01T10:00:00"},
            {"naam": "traag", "responstijd_uren": 8, "aanvraag": "2026-12-01T09:00:00",
             "reactie": "2026-12-01T20:00:00"},
        ])
        self.assertTrue(uit["per_klant"]["snel"]["binnen_tijd"])
        self.assertEqual(uit["te_laat"], ["traag"])


class FeedbackEnPaginaTest(unittest.TestCase):
    def setUp(self) -> None:
        self.map = Path(tempfile.mkdtemp())

    def test_klantfeedback_rekent_gemiddelde(self) -> None:
        uit = klant_samenwerking.klantfeedback([
            {"klant": "A", "cijfer": 5}, {"klant": "A", "cijfer": 4},
            {"klant": "B", "cijfer": 3},
        ])
        self.assertEqual(uit["per_klant"]["A"]["gemiddelde"], 4.5)
        self.assertEqual(uit["aantal"], 3)
        self.assertEqual(uit["verdeling"][4], 1)

    def test_klantfeedback_weigert_onmogelijk_cijfer(self) -> None:
        with self.assertRaises(ValueError):
            klant_samenwerking.klantfeedback([{"klant": "A", "cijfer": 9}])

    def test_statuspagina_toont_de_voortgang(self) -> None:
        pad = klant_samenwerking.statuspagina({
            "naam": "Serie A", "klant": "RTL", "datum": "2026-12-14",
            "stappen": [{"stap": "inname", "gedaan": True},
                        {"stap": "controle", "gedaan": False}],
        }, self.map / "status.html")
        inhoud = pad.read_text(encoding="utf-8")
        self.assertIn("Serie A", inhoud)
        self.assertIn("1 van 2", inhoud)
        self.assertNotIn("http", inhoud)


class MeldingEnVertrouwelijkTest(unittest.TestCase):
    def setUp(self) -> None:
        self.map = Path(tempfile.mkdtemp())

    def test_melding_naar_klant_schrijft_bericht_en_log(self) -> None:
        uit = klant_samenwerking.melding_naar_klant(
            {"klant": "RTL", "productie": "Serie A"}, self.map)
        self.assertTrue(Path(uit["bestand"]).is_file())
        log = Path(uit["log"]).read_text(encoding="utf-8")
        self.assertIn("Serie A", log)
        self.assertEqual(uit["kanaal"], "e-mail")

    def test_vertrouwelijkheid_toetst_toegang(self) -> None:
        uit = klant_samenwerking.vertrouwelijkheid("Geheim project", niveau="geheim",
                                                   toegestaan=("Tom",), vraagt="Sanne")
        self.assertFalse(uit["toegang"])
        wel = klant_samenwerking.vertrouwelijkheid("Geheim project", niveau="geheim",
                                                   toegestaan=("Tom",), vraagt="Tom")
        self.assertTrue(wel["toegang"])
        open_ = klant_samenwerking.vertrouwelijkheid("Open", niveau="openbaar", vraagt="Wie")
        self.assertTrue(open_["toegang"])

    def test_vertrouwelijkheid_weigert_onbekend_niveau(self) -> None:
        with self.assertRaises(ValueError):
            klant_samenwerking.vertrouwelijkheid("P", niveau="topgeheim")


class GeheimhoudingEnNaamgevingTest(unittest.TestCase):
    def test_geheimhoudingsbevestiging_met_controlesom(self) -> None:
        bewijs = klant_samenwerking.geheimhoudingsbevestiging(
            "Serie A", ["RTL", "Werdens Media"], wie="Tom",
            wanneer=datetime(2026, 12, 14, 9, 0))
        self.assertTrue(klant_samenwerking.controleer_geheimhouding(bewijs)["klopt"])
        bewijs["partijen"].append("Indringer")
        self.assertFalse(klant_samenwerking.controleer_geheimhouding(bewijs)["klopt"])

    def test_klantspecifieke_naamgeving_hernoemt_volgens_patroon(self) -> None:
        uit = klant_samenwerking.klantspecifieke_naamgeving(
            [{"naam": "A001.mxf"}, {"naam": "A002.mxf"}],
            "{klant}_{productie}_{volgnummer}.mxf",
            klant="RTL", productie="Serie A")
        self.assertEqual([r["nieuw"] for r in uit["regels"]],
                         ["RTL_Serie A_001.mxf", "RTL_Serie A_002.mxf"])
        self.assertEqual(uit["dubbelen"], [])

    def test_klantspecifieke_naamgeving_meldt_dubbele_namen(self) -> None:
        uit = klant_samenwerking.klantspecifieke_naamgeving(
            [{"naam": "A"}, {"naam": "B"}], "{productie}.mxf", productie="Serie A")
        self.assertEqual(uit["dubbelen"], ["Serie A.mxf"])


if __name__ == "__main__":
    unittest.main()
