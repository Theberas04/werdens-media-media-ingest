"""Tests voor groep G van het 250-boek (opties 104-120): controle, logboek en naleving."""
from __future__ import annotations

import tempfile
import unittest
from datetime import date, datetime
from pathlib import Path

from naslag import controle_naleving as cn
class LogboekTest(unittest.TestCase):
    def _regels(self) -> list[dict]:
        return [
            {"datum": "2026-12-14T09:00:00", "wie": "Tom", "kaart": "A001", "resultaat": "ok"},
            {"datum": "2026-12-14T10:00:00", "wie": "Sanne", "kaart": "A002", "resultaat": "ok"},
            {"datum": "2026-12-15T09:00:00", "wie": "Tom", "kaart": "A001", "resultaat": "mislukt"},
        ]

    def test_dagzegel_dekt_alleen_die_dag(self) -> None:
        uit = cn.dagzegel_logboek(self._regels(), "2026-12-14")
        self.assertEqual(uit["aantal"], 2)
        self.assertEqual(len(uit["zegel"]), 64)

    def test_dagzegel_verandert_als_een_regel_verandert(self) -> None:
        eerste = cn.dagzegel_logboek(self._regels(), "2026-12-14")["zegel"]
        aangepast = self._regels()
        aangepast[0]["wie"] = "Iemand anders"
        tweede = cn.dagzegel_logboek(aangepast, "2026-12-14")["zegel"]
        self.assertNotEqual(eerste, tweede)

    def test_dagzegel_zonder_regels(self) -> None:
        uit = cn.dagzegel_logboek(self._regels(), "2026-12-31")
        self.assertEqual(uit["aantal"], 0)
        self.assertIn("Geen logregels", uit["tekst"])

    def test_centrale_logserver_schrijft_en_leest_terug(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            pad = Path(tmp) / "centraal.jsonl"
            uit = cn.naar_centrale_logserver(pad, [{"wat": "inname"}, {"wat": "controle"}],
                                             bron="WERKSTATION-1")
            self.assertEqual(uit["verstuurd"], 2)
            self.assertEqual(uit["in_centrale_log"], 2)
            self.assertIn("WERKSTATION-1", pad.read_text(encoding="utf-8"))
            cn.naar_centrale_logserver(pad, [{"wat": "derde"}])
            self.assertEqual(len(pad.read_text(encoding="utf-8").splitlines()), 3)

    def test_bewaarplicht_splitst_in_bewaren_en_vervallen(self) -> None:
        uit = cn.bewaarplicht(self._regels(), dagen=1, nu=date(2026, 12, 15))
        self.assertEqual(uit["vervallen"], 0)
        self.assertEqual(uit["bewaren"], 3)
        oud = cn.bewaarplicht(self._regels(), dagen=0, nu=date(2026, 12, 16))
        self.assertEqual(oud["vervallen"], 3)
        self.assertEqual(oud["bewaren"], 0)

    def test_bewaarplicht_laat_onleesbare_datum_staan(self) -> None:
        uit = cn.bewaarplicht([{"datum": "geen datum"}], dagen=0, nu=date(2026, 12, 16))
        self.assertEqual(uit["bewaren"], 1)

    def test_bewaarplicht_weigert_negatieve_termijn(self) -> None:
        with self.assertRaises(ValueError):
            cn.bewaarplicht([], dagen=-1)


class HerkomstEnGevoeligheidTest(unittest.TestCase):
    def setUp(self) -> None:
        self.map = Path(tempfile.mkdtemp())

    def test_verklaring_van_herkomst_berekent_echte_checksums(self) -> None:
        bestand = self.map / "clip.mov"
        bestand.write_bytes(b"beeldmateriaal")
        uit = cn.verklaring_van_herkomst("KAART-A001", [bestand])
        self.assertEqual(uit["aantal_bestanden"], 1)
        self.assertEqual(uit["totaal_bytes"], len(b"beeldmateriaal"))
        self.assertEqual(len(uit["bestanden"][0]["sha256"]), 64)
        self.assertEqual(len(uit["zegel"]), 64)

    def test_verklaring_meldt_ontbrekend_bestand(self) -> None:
        uit = cn.verklaring_van_herkomst("A001", [self.map / "weg.mov"])
        self.assertFalse(uit["bestanden"][0]["aanwezig"])

    def test_verklaring_schrijft_json_weg(self) -> None:
        bestand = self.map / "a.bin"
        bestand.write_bytes(b"x")
        doel = self.map / "verklaring.json"
        uit = cn.verklaring_van_herkomst("A001", [bestand], schrijf_pad=doel)
        self.assertTrue(doel.is_file())
        self.assertEqual(uit["geschreven"], str(doel))

    def test_register_merkt_gevoelig_materiaal(self) -> None:
        uit = cn.persoonsgegevensregister([
            {"productie": "Film1", "soort": "gezicht"},
            {"productie": "Film1", "soort": "landschap"},
            {"productie": "Film2", "soort": "stem"},
            {"productie": "Film2", "soort": "overig", "gevoelig": True},
        ])
        self.assertEqual(uit["gevoelig"], 3)
        self.assertEqual(uit["per_productie"]["Film2"], 2)

    def test_bestandshistorie_volgt_een_bestand(self) -> None:
        gebeurtenissen = [
            {"bestand": "a.mov", "actie": "inname", "datum": "2026-12-14T09:00:00"},
            {"bestand": "b.mov", "actie": "inname", "datum": "2026-12-14T09:05:00"},
            {"bestand": "a.mov", "actie": "controle", "datum": "2026-12-14T09:10:00"},
        ]
        uit = cn.bestandshistorie(gebeurtenissen, "a.mov")
        self.assertEqual(uit["aantal"], 2)
        self.assertTrue(uit["is_ingenomen"])
        self.assertTrue(uit["is_gecontroleerd"])
        self.assertEqual(uit["laatste"], "2026-12-14T09:10:00")

    def test_bestandshistorie_zonder_gebeurtenissen(self) -> None:
        self.assertIn("Niets bekend", cn.bestandshistorie([], "x.mov")["tekst"])


class WieEnWatTest(unittest.TestCase):
    def test_toegangsrapport_groepeert_per_productie(self) -> None:
        uit = cn.toegangsrapport([
            {"wie": "Tom", "productie": "Film1", "moment": "2026-12-14T09:00:00"},
            {"wie": "Tom", "productie": "Film1", "moment": "2026-12-14T11:00:00"},
            {"wie": "Sanne", "productie": "Film2", "moment": "2026-12-14T10:00:00"},
        ])
        self.assertEqual(uit["aantal_producties"], 2)
        film1 = uit["producties"]["Film1"]["gebruikers"]["Tom"]
        self.assertEqual(film1["keer"], 2)
        self.assertEqual(film1["laatste"], "2026-12-14T11:00:00")

    def test_wijzigingsrapport_vindt_echt_de_verschillen(self) -> None:
        uit = cn.wijzigingsrapport({"kleur": "blauw", "maat": 10},
                                   {"kleur": "rood", "extra": True},
                                   wie="Tom", nu=datetime(2026, 12, 14, 9, 0))
        velden = {w["veld"]: w["soort"] for w in uit["wijzigingen"]}
        self.assertEqual(velden, {"kleur": "gewijzigd", "maat": "verwijderd", "extra": "toegevoegd"})
        self.assertEqual(uit["wie"], "Tom")

    def test_wijzigingsrapport_zonder_verschil(self) -> None:
        uit = cn.wijzigingsrapport({"a": 1}, {"a": 1}, wie="Tom")
        self.assertEqual(uit["aantal"], 0)
        self.assertIn("Geen wijzigingen", uit["tekst"])


class OndertekenenEnVerzegelenTest(unittest.TestCase):
    def setUp(self) -> None:
        self.bron = Path(tempfile.mkdtemp())
        self.doel = Path(tempfile.mkdtemp())

    def _vul(self, bron: dict) -> None:
        for naam, inhoud in bron.items():
            (self.bron / naam).write_bytes(inhoud)
            (self.doel / naam).write_bytes(inhoud)

    def test_hercontrole_op_verzoek_ziet_geen_verschil(self) -> None:
        self._vul({"a.mov": b"een", "b.mov": b"twee"})
        uit = cn.hercontrole_op_verzoek(self.bron, self.doel, aangevraagd_door="Klant X")
        self.assertTrue(uit["gelijk"])
        self.assertEqual(uit["gecontroleerd"], 2)

    def test_hercontrole_op_verzoek_vindt_een_gewijzigd_bestand(self) -> None:
        self._vul({"a.mov": b"een"})
        (self.doel / "a.mov").write_bytes(b"ander")
        uit = cn.hercontrole_op_verzoek(self.bron, self.doel, aangevraagd_door="Klant X")
        self.assertFalse(uit["gelijk"])
        self.assertEqual(uit["verschillen"][0]["pad"], "a.mov")

    def test_hercontrole_op_verzoek_weigert_ontbrekende_map(self) -> None:
        with self.assertRaises(NotADirectoryError):
            cn.hercontrole_op_verzoek(self.bron, self.bron / "weg", aangevraagd_door="X")

    def test_digitale_handtekening_is_na_te_gaan(self) -> None:
        overdracht = {"kaart": "A001", "naar": "Klant X", "bytes": 1000}
        uit = cn.digitale_handtekening(overdracht, sleutel="geheim")
        self.assertEqual(uit["algoritme"], "HMAC-SHA256")
        goed = cn.controleer_handtekening(overdracht, "geheim", uit["handtekening"])
        self.assertTrue(goed["geldig"])
        fout = cn.controleer_handtekening(overdracht, "ander", uit["handtekening"])
        self.assertFalse(fout["geldig"])

    def test_productie_verzegelen_en_controleren(self) -> None:
        verzegeld = cn.verzegel_productie({"naam": "Film", "kaarten": 3, "bytes": 500})
        self.assertEqual(len(verzegeld["zegel"]), 64)
        self.assertTrue(cn.controleer_zegel(verzegeld)["ongewijzigd"])
        verzegeld["bytes"] = 999
        self.assertFalse(cn.controleer_zegel(verzegeld)["ongewijzigd"])


class PapierenBewijsTest(unittest.TestCase):
    def setUp(self) -> None:
        self.map = Path(tempfile.mkdtemp())

    def test_beoordeel_land_ziet_een_tekortkoming(self) -> None:
        uit = cn.beoordeel_land("FR", {"bewaardagen": 100, "versleuteld": False})
        self.assertFalse(uit["voldoet"])
        self.assertIn("bewaartermijn", uit["tekortkomingen"])
        self.assertIn("versleuteling", uit["tekortkomingen"])
        self.assertIn("toestemming", uit["tekortkomingen"])

    def test_beoordeel_land_keurt_een_goede_opslag_goed(self) -> None:
        uit = cn.beoordeel_land("DE", {"bewaardagen": 800, "versleuteld": True})
        self.assertTrue(uit["voldoet"])

    def test_beoordeel_land_weigert_onbekend_land(self) -> None:
        with self.assertRaises(ValueError):
            cn.beoordeel_land("XX", {})

    def test_verzekeringsbewijs_schrijft_echte_cijfers(self) -> None:
        doel = self.map / "verzekering.txt"
        pad = cn.verzekeringsbewijs([
            {"naam": "Film1", "kaarten": 2, "bytes": 1024 ** 4, "gecontroleerd": True},
            {"naam": "Film2", "kaarten": 1, "bytes": 1024 ** 4, "gecontroleerd": False},
        ], doel, maatschappij="Verzekeraar BV")
        tekst = pad.read_text(encoding="utf-8")
        self.assertIn("Verzekeraar BV", tekst)
        self.assertIn("Film2", tekst)
        self.assertIn("NIET GECONTROLEERD", tekst)
        self.assertIn("2.000 TB", tekst)


class ZoekenEnBundelenTest(unittest.TestCase):
    def _regels(self) -> list[dict]:
        return [
            {"datum": "2026-12-14T09:00:00", "wie": "Tom", "kaart": "A001",
             "resultaat": "ok", "bericht": ""},
            {"datum": "2026-12-14T10:00:00", "wie": "Sanne", "kaart": "A002",
             "resultaat": "mislukt", "bericht": "leesfout"},
            {"datum": "2026-12-15T09:00:00", "wie": "tom", "kaart": "B001",
             "resultaat": "mislukt", "bericht": "leesfout"},
        ]

    def test_zoeken_op_gebruiker_zonder_hoofdlettergevoel(self) -> None:
        uit = cn.zoek_in_logboek(self._regels(), gebruiker="tom")
        self.assertEqual(len(uit), 2)

    def test_zoeken_op_datum_en_resultaat(self) -> None:
        uit = cn.zoek_in_logboek(self._regels(), datum="2026-12-15", resultaat="mislukt")
        self.assertEqual(len(uit), 1)
        self.assertEqual(uit[0]["kaart"], "B001")

    def test_zoeken_op_kaart(self) -> None:
        self.assertEqual(len(cn.zoek_in_logboek(self._regels(), kaart="A00")), 2)

    def test_zoeken_zonder_filters_geeft_alles_terug(self) -> None:
        self.assertEqual(len(cn.zoek_in_logboek(self._regels())), 3)

    def test_bundel_foutmeldingen_telt_samen(self) -> None:
        uit = cn.bundel_foutmeldingen([
            {"bericht": "leesfout", "datum": "2026-12-14T10:00:00", "kaart": "A002"},
            {"bericht": "leesfout", "datum": "2026-12-15T09:00:00", "kaart": "B001"},
            {"bericht": "stroomuitval", "datum": "2026-12-16T09:00:00", "kaart": "A001"},
        ])
        self.assertEqual(uit["aantal_bundels"], 2)
        self.assertEqual(uit["aantal_meldingen"], 3)
        self.assertEqual(uit["bundels"][0]["bericht"], "leesfout")
        self.assertEqual(uit["bundels"][0]["aantal"], 2)
        self.assertEqual(uit["bundels"][0]["kaarten"], ["A002", "B001"])

    def test_bundel_foutmeldingen_zonder_fouten(self) -> None:
        self.assertIn("Geen foutmeldingen", cn.bundel_foutmeldingen([])["tekst"])


class TabelTest(unittest.TestCase):
    def test_optielijst_dekt_105_tot_en_met_119(self) -> None:
        nummers = [o["nummer"] for o in cn.OPTIES]
        self.assertEqual(nummers, list(range(105, 120)))
        self.assertTrue(all(callable(o["functie"]) for o in cn.OPTIES))

    def test_beschrijf_toont_de_opties_en_de_landregels(self) -> None:
        tekst = cn.beschrijf()
        self.assertIn("Logboek ondertekend", tekst)
        self.assertIn("dagzegel_logboek", tekst)
        self.assertIn("Nederland", tekst)


if __name__ == "__main__":
    unittest.main()
