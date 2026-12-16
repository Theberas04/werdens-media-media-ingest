"""Tests voor de controles van groep K (500-boek 201-220).

De controlesommen worden tegen een onafhankelijk narekende waarde getoetst (de
bekende sha256/sha512 van 'abc'), zodat de test geen kringetje is: een functie die
altijd dezelfde uitkomst geeft zou hier niet doorheen komen.
"""
from __future__ import annotations

import hashlib
import tempfile
import unittest
import zlib
from pathlib import Path

from inname import verificatie
class ControlesommenTest(unittest.TestCase):
    def setUp(self) -> None:
        self.map = Path(tempfile.mkdtemp())
        self.bestand = self.map / "clip01.mov"
        self.bestand.write_bytes(b"abc")

    def test_sha256_klopt_met_de_bekende_waarde(self) -> None:
        self.assertEqual(verificatie.digest_van(self.bestand, "sha256"),
                         "ba7816bf8f01cfea414140de5dae2223b00361a396177a9cb410ff61f20015ad")
        self.assertEqual(verificatie.digest_van(self.bestand),
                         hashlib.sha256(b"abc").hexdigest())

    def test_sha512_klopt_met_de_bekende_waarde(self) -> None:
        self.assertEqual(
            verificatie.digest_van(self.bestand, "sha512"),
            "ddaf35a193617abacc417349ae20413112e6fa4e89a97ea20a9eeee64b55d39a"
            "2192992a274fc1a836ba3c23a3feebbd454d4423643ce80e2a9ac94fa54ca49f")

    def test_crc32_klopt_met_zlib(self) -> None:
        self.assertEqual(verificatie.digest_van(self.bestand, "crc32"),
                         f"{zlib.crc32(b'abc') & 0xFFFFFFFF:08x}")

    def test_onbekende_controlesom_weigert(self) -> None:
        with self.assertRaises(ValueError) as ctx:
            verificatie.digest_van(self.bestand, "md5")
        self.assertIn("sha256", str(ctx.exception))

    def test_niet_beschikbare_controlesom_zegt_het(self) -> None:
        """BLAKE3 en XXH3 zitten niet in de standaardbibliotheek: weiger, gok niet."""
        for naam in ("blake3", "xxh3"):
            with self.subTest(naam=naam):
                if verificatie.ALGORITMEN[naam]["beschikbaar"]():
                    self.skipTest(f"{naam} is op deze machine wel aanwezig")
                with self.assertRaises(RuntimeError) as ctx:
                    verificatie.digest_van(self.bestand, naam)
                self.assertIn(naam, str(ctx.exception).lower())

    def test_verkiesbare_algoritmen_bevat_sha256(self) -> None:
        self.assertIn("sha256", verificatie.verkiesbare_algoritmen())
        self.assertIn("sha512", verificatie.verkiesbare_algoritmen())
        self.assertIn("crc32", verificatie.verkiesbare_algoritmen())


class VergelijkingenTest(unittest.TestCase):
    def setUp(self) -> None:
        self.wortel = Path(tempfile.mkdtemp())
        self.bron = self.wortel / "bron"
        self.doen = self.wortel / "doel"
        self.bron.mkdir()
        self.doen.mkdir()
        for naam, inhoud in (("clip02.mov", b"twee"), ("clip03.mov", b"drie")):
            (self.bron / naam).write_bytes(inhoud)
            (self.doen / naam).write_bytes(inhoud)

    def test_grootte_gelijk(self) -> None:
        uit = verificatie.bestandsgrootte_vergelijking(self.bron / "clip02.mov",
                                                       self.doen / "clip02.mov")
        self.assertTrue(uit["gelijk"])

    def test_grootte_ongelijk_geeft_advies(self) -> None:
        (self.doen / "clip02.mov").write_bytes(b"twee2")
        uit = verificatie.bestandsgrootte_vergelijking(self.bron / "clip02.mov",
                                                       self.doen / "clip02.mov")
        self.assertFalse(uit["gelijk"])
        self.assertTrue(uit["advies"])

    def test_aantal_en_mapvergelijking_vindt_ontbrekend_bestand(self) -> None:
        (self.doen / "clip03.mov").unlink()
        uit = verificatie.bestandsaantal_vergelijking(self.bron, self.doen)
        self.assertFalse(uit["gelijk"])
        self.assertEqual(uit["ontbreekt_in_doel"], ["clip03.mov"])
        totaal = verificatie.volledige_mapvergelijking(self.bron, self.doen)
        self.assertFalse(totaal["gelijk"])
        self.assertEqual(totaal["verschillen"][0]["soort"], "ontbreekt")

    def test_mapvergelijking_vindt_ander_maar_even_groot_bestand(self) -> None:
        (self.doen / "clip02.mov").write_bytes(b"drie")
        uit = verificatie.volledige_mapvergelijking(self.bron, self.doen)
        self.assertFalse(uit["gelijk"])
        self.assertIn("sha256", uit["verschillen"][0]["soort"])

    def test_bitvergelijk_geeft_de_afwijkende_byte(self) -> None:
        (self.doen / "clip02.mov").write_bytes(b"twee")
        uit = verificatie.bitvergelijk(self.bron / "clip02.mov", self.doen / "clip02.mov")
        self.assertTrue(uit["gelijk"])
        (self.doen / "clip02.mov").write_bytes(b"tXee")
        uit = verificatie.bitvergelijk(self.bron / "clip02.mov", self.doen / "clip02.mov")
        self.assertFalse(uit["gelijk"])
        self.assertEqual(uit["verschil_op"], 1)

    def test_steekproefcontrole_keurt_een_goede_kopie_goed(self) -> None:
        uit = verificatie.steekproefcontrole(self.bron, self.doen, aantal=1)
        self.assertTrue(uit["gelijk"])

    def test_steekproefcontrole_ziet_een_slechte_kopie(self) -> None:
        (self.doen / "clip03.mov").unlink()
        uit = verificatie.steekproefcontrole(self.bron, self.doen, aantal=2)
        self.assertFalse(uit["gelijk"])

    def test_mediavergelijking_combineert_de_zeven(self) -> None:
        uit = verificatie.mediavergelijking(self.bron, self.doen, steekproef=1)
        self.assertTrue(uit["gelijk"])

    def test_teruglezen_geeft_de_echte_digest(self) -> None:
        uit = verificatie.teruglezen(self.doen / "clip02.mov")
        self.assertEqual(uit["digest"], hashlib.sha256(b"twee").hexdigest())

    def test_leesfouten_registreren_is_schoon(self) -> None:
        uit = verificatie.leesfouten_registreren(self.bron / "clip02.mov", blokgrootte=2)
        self.assertTrue(uit["schoon"])
        self.assertEqual(uit["gelezen_bytes"], 4)

    def test_bestandstype_controleren_meldt_een_rariteit(self) -> None:
        (self.bron / "aantekeningen.txt").write_text("iets", encoding="utf-8")
        uit = verificatie.bestandstype_controleren(self.bron)
        self.assertIn("aantekeningen.txt", uit["onverwacht"])

    def test_metadatacontrole_verzint_niets(self) -> None:
        uit = verificatie.metadatacontrole(self.bron / "clip02.mov")
        self.assertEqual(uit["velden"]["camera"], "niet in dit bestand")


class StructuurTest(unittest.TestCase):
    def test_gaten_in_nummering_meldt_het_ontbrekende_nummer(self) -> None:
        uit = verificatie.gaten_in_nummering(["A001C001.mov", "A001C002.mov", "A001C004.mov"])
        self.assertEqual(uit["gaten"], [3])
        self.assertFalse(uit["compleet"])

    def test_gaten_in_nummering_geen_gaten(self) -> None:
        uit = verificatie.gaten_in_nummering(["clip001.mov", "clip002.mov"])
        self.assertTrue(uit["compleet"])

    def test_dubbele_hashes_vindt_dubbel_materiaal(self) -> None:
        uit = verificatie.dubbele_hashes({"a.mov": "x", "b.mov": "x", "c.mov": "y"})
        self.assertEqual(uit["dubbele"], {"x": ["a.mov", "b.mov"]})
        self.assertFalse(uit["schoon"])

    def test_oude_hashlijsten_hergebruiken_benoemt_elke_soort(self) -> None:
        oud = {"a.mov": "1", "b.mov": "2", "d.mov": "4"}
        nieuw = {"a.mov": "1", "b.mov": "9", "c.mov": "3"}
        uit = verificatie.oude_hashlijsten_hergebruiken(nieuw, oud)
        self.assertEqual(uit["ongewijzigd"], ["a.mov"])
        self.assertEqual(uit["gewijzigd"], ["b.mov"])
        self.assertEqual(uit["nieuw"], ["c.mov"])
        self.assertEqual(uit["verdwenen"], ["d.mov"])


class HercontroleTest(unittest.TestCase):
    def test_periodieke_hercontrole_kiest_de_juiste_kaarten(self) -> None:
        uit = verificatie.periodieke_hercontrole(
            [("CAM-A-001", "2026-11-01", "maand"), ("CAM-A-002", "2026-12-10", "maand"),
             ("CAM-A-003", "2025-01-01", "jaar")],
            vandaag="2026-12-14")
        self.assertEqual(uit["aan_de_beurt"], ["CAM-A-001", "CAM-A-003"])


class TabelTest(unittest.TestCase):
    def test_tabel_heeft_twintig_controles_met_de_juiste_nummers(self) -> None:
        tabel = verificatie.tabel()
        self.assertEqual([r["nummer"] for r in tabel], list(range(201, 221)))

    def test_elke_controle_heeft_een_naam_en_soort(self) -> None:
        for regel in verificatie.tabel():
            with self.subTest(nummer=regel["nummer"]):
                self.assertTrue(regel["naam"])
                self.assertTrue(regel["soort"])

    def test_beschikbaarheid_klopt_met_de_algoritmen(self) -> None:
        tabel = {r["nummer"]: r for r in verificatie.tabel()}
        for nummer, naam in ((201, "sha256"), (202, "sha512"), (205, "crc32")):
            with self.subTest(nummer=nummer):
                self.assertTrue(tabel[nummer]["beschikbaar"])
                self.assertEqual(verificatie.ALGORITMEN[naam]["beschikbaar"](), True)

    def test_beschrijf_noemt_elke_controle(self) -> None:
        tekst = verificatie.beschrijf()
        for regel in verificatie.tabel():
            self.assertIn(regel["naam"], tekst)


if __name__ == "__main__":
    unittest.main()
