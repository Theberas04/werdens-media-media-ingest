"""Tests voor groep C (250-boek 37-53): opslag, RAID en archief."""
from __future__ import annotations

import tempfile
import unittest
from datetime import date, datetime
from pathlib import Path

from opslag import opslag_archief
from opslag.opslag_archief import Archiefindex


class RaidEnSchijvenTest(unittest.TestCase):
    def test_raid1_gebruikt_de_kleinste_schijf(self) -> None:
        uit = opslag_archief.raid1_bestemming([
            {"naam": "SSD-A", "capaciteit": 4_000_000_000_000, "vrij": 3_000_000_000_000,
             "snelheid_mbps": 800},
            {"naam": "SSD-B", "capaciteit": 2_000_000_000_000, "vrij": 1_500_000_000_000,
             "snelheid_mbps": 500},
        ])
        self.assertEqual(uit["capaciteit_bytes"], 2_000_000_000_000)
        self.assertEqual(uit["spiegelfactor"], 2)
        self.assertEqual(uit["verspilde_bytes"], 2_000_000_000_000)
        self.assertEqual(uit["schrijven_mbps"], 500.0)
        self.assertEqual(uit["lezen_mbps"], 1300.0)

    def test_raid1_weigert_meer_dan_twee_schijven(self) -> None:
        with self.assertRaises(opslag_archief.OpslagError):
            opslag_archief.raid1_bestemming([{"naam": "A", "capaciteit": 1}])

    def test_vergelijk_schijven_wijst_de_oudste_met_fouten_aan(self) -> None:
        uit = opslag_archief.vergelijk_schijven(
            {"naam": "A", "capaciteit_bytes": 4 * opslag_archief.TB,
             "vrij_bytes": 3 * opslag_archief.TB, "lees_mbps": 900, "schrijf_mbps": 800,
             "leeftijd_jaren": 1, "fouten": 0},
            {"naam": "B", "capaciteit_bytes": 2 * opslag_archief.TB,
             "vrij_bytes": 2 * opslag_archief.TB, "lees_mbps": 500, "schrijf_mbps": 450,
             "leeftijd_jaren": 5, "fouten": 2},
        )
        self.assertEqual(uit["winst"]["a"], 6)
        self.assertEqual(uit["vervangen_eerst"], "b")
        self.assertIn("B is het eerst", uit["tekst"])


class VerplaatsenTest(unittest.TestCase):
    def setUp(self) -> None:
        self.basis = Path(tempfile.mkdtemp())

    def _maak_bron(self, naam: str, inhoud: bytes = b"x" * 10) -> Path:
        bron = self.basis / naam
        (bron / "sub").mkdir(parents=True)
        (bron / "clip.mxf").write_bytes(inhoud)
        (bron / "sub" / "audio.wav").write_bytes(b"a" * 5)
        return bron

    def test_naar_archiefschijf_weigert_zonder_goedkeuring(self) -> None:
        bron = self._maak_bron("P001")
        uit = opslag_archief.naar_archiefschijf("P001", bron=bron,
                                                archief=self.basis / "archief")
        self.assertFalse(uit["goedgekeurd"])
        self.assertEqual(uit["verplaatst"], 0)
        self.assertTrue(bron.is_dir())

    def test_naar_archiefschijf_verplaatst_na_goedkeuring(self) -> None:
        bron = self._maak_bron("P001")
        archief = self.basis / "archief"
        uit = opslag_archief.naar_archiefschijf("P001", bron=bron, archief=archief,
                                                goedgekeurd=True)
        self.assertEqual(uit["verplaatst"], 2)
        self.assertEqual(uit["bytes"], 15)
        self.assertFalse(bron.exists())
        self.assertTrue((archief / "P001" / "clip.mxf").is_file())
        self.assertTrue((archief / "P001" / "sub" / "audio.wav").is_file())

    def test_terugzetten_uit_archief_laat_archief_staan(self) -> None:
        archief = self.basis / "archief"
        (archief / "P001").mkdir(parents=True)
        (archief / "P001" / "clip.mxf").write_bytes(b"y" * 20)
        doel = self.basis / "ssd"
        uit = opslag_archief.zet_terug_uit_archief("P001", archief=archief, doel=doel)
        self.assertEqual(uit["aantal"], 1)
        self.assertTrue((doel / "clip.mxf").is_file())
        self.assertTrue((archief / "P001" / "clip.mxf").is_file())

    def test_terugzetten_weigert_een_onbekende_productie(self) -> None:
        with self.assertRaises(opslag_archief.OpslagError):
            opslag_archief.zet_terug_uit_archief("weg", archief=self.basis / "archief",
                                                 doel=self.basis / "ssd")

    def test_quarantaine_verplaatst_en_gooit_niets_weg(self) -> None:
        bestand = self.basis / "oud.mxf"
        bestand.write_bytes(b"q" * 7)
        uit = opslag_archief.verplaats_naar_quarantaine(
            [bestand], quarantaine_map=self.basis / "quarantaine",
            nu=datetime(2026, 12, 14, 10, 0))
        self.assertEqual(uit["aantal"], 1)
        self.assertFalse(bestand.exists())
        self.assertEqual(uit["bytes"], 7)
        self.assertEqual(len(list((self.basis / "quarantaine").iterdir())), 1)


class TapeEnBewaarbeleidTest(unittest.TestCase):
    def test_lto_catalogus_vult_tapes_en_begint_een_nieuwe(self) -> None:
        tb = opslag_archief.TB
        uit = opslag_archief.lto_catalogus(
            [{"productie": "P1", "klant": "K", "grootte": 4 * tb},
             {"productie": "P2", "klant": "K", "grootte": 5 * tb},
             {"productie": "P3", "klant": "L", "grootte": 4 * tb}],
            tape_capaciteit_bytes=10 * tb)
        self.assertEqual(uit["aantal_tapes"], 2)
        self.assertEqual([i["productie"] for i in uit["tapes"][0]["inhoud"]], ["P1", "P2"])
        self.assertEqual([i["productie"] for i in uit["tapes"][1]["inhoud"]], ["P3"])
        self.assertAlmostEqual(uit["tapes"][0]["vulgraad"], 0.9)

    def test_lto_catalogus_weigert_een_te_grote_partij(self) -> None:
        with self.assertRaises(opslag_archief.OpslagError):
            opslag_archief.lto_catalogus([{"productie": "groot", "grootte": 99}],
                                         tape_capaciteit_bytes=10)

    def test_schrijf_catalogus_zet_een_leesbaar_bestand_neer(self) -> None:
        map_ = Path(tempfile.mkdtemp())
        catalogus = opslag_archief.lto_catalogus(
            [{"productie": "P1", "klant": "K", "grootte": 5 * opslag_archief.TB}],
            tape_capaciteit_bytes=10 * opslag_archief.TB)
        pad = opslag_archief.schrijf_catalogus(catalogus, map_ / "lto.txt")
        tekst = pad.read_text(encoding="utf-8")
        self.assertIn("Tape 1", tekst)
        self.assertIn("P1", tekst)

    def test_bewaarbeleid_rekent_de_vervaldatum_uit(self) -> None:
        uit = opslag_archief.bewaarbeleid("P1", dagen=30, vanaf="2026-01-01",
                                          nu=date(2026, 1, 15))
        self.assertEqual(uit["vervalt_op"], "2026-01-31")
        self.assertFalse(uit["mag_weg"])
        oud = opslag_archief.bewaarbeleid("P1", dagen=30, vanaf="2026-01-01",
                                          nu=date(2026, 3, 1))
        self.assertTrue(oud["mag_weg"])

    def test_bewaarbeleid_weigert_een_negatieve_termijn(self) -> None:
        with self.assertRaises(opslag_archief.OpslagError):
            opslag_archief.bewaarbeleid("P1", dagen=-1, vanaf="2026-01-01")


class LabelsEnStructuurTest(unittest.TestCase):
    def setUp(self) -> None:
        self.map = Path(tempfile.mkdtemp())

    def test_opslaglabel_bevat_productie_datum_en_kaarten(self) -> None:
        label = opslag_archief.opslaglabel("Docu", "Omroep X", datum="2026-12-14",
                                           kaartnummers=["C001", "C002"],
                                           termijn_jaren=5)
        self.assertEqual(label["datum"], "2026-12-14")
        self.assertIn("C001, C002", label["tekst"])
        self.assertIn("5 jaar", label["tekst"])

    def test_schrijf_opslaglabel_maakt_een_bestand(self) -> None:
        label = opslag_archief.opslaglabel("Docu", "K", datum="2026-12-14",
                                           kaartnummers=[])
        pad = opslag_archief.schrijf_opslaglabel(label, self.map / "label.txt")
        self.assertTrue(pad.is_file())
        self.assertIn("OPSLAGLABEL", pad.read_text(encoding="utf-8"))

    def test_mapstructuur_per_klant_maakt_en_herkent_mappen(self) -> None:
        uit = opslag_archief.maak_klantstructuur(self.map, "Omroep X", productie="Docu")
        self.assertEqual(len(uit["aangemaakt"]), len(opslag_archief.KLANT_MAPPEN))
        vindplaats = self.map / "Omroep X" / "Docu"
        self.assertTrue((vindplaats / "01_RAW").is_dir())
        tweede = opslag_archief.maak_klantstructuur(self.map, "Omroep X", productie="Docu")
        self.assertEqual(tweede["aangemaakt"], [])
        self.assertEqual(len(tweede["bestond_al"]), len(opslag_archief.KLANT_MAPPEN))


class ArchiefindexTest(unittest.TestCase):
    def setUp(self) -> None:
        self.map = Path(tempfile.mkdtemp())

    def test_index_schrijft_en_leest_terug(self) -> None:
        index = Archiefindex(self.map / "index.json")
        index.voeg_toe(productie="P1", klant="K", kaarten=["C001"], locatie="LTO-1",
                       grootte=1_000, nu=datetime(2026, 12, 14, 9, 0))
        index.voeg_toe(productie="P2", klant="L", kaarten=["C002"], locatie="LTO-2",
                       grootte=2_000)
        self.assertEqual(len(index.inhoud()), 2)
        self.assertEqual(index.zoek(klant="K")[0]["productie"], "P1")
        self.assertEqual(index.totaal()["grootte"], 3_000)
        self.assertEqual(index.totaal()["klanten"], ["K", "L"])

    def test_index_op_een_leeg_bestand_geeft_niets(self) -> None:
        index = Archiefindex(self.map / "nieuw.json")
        self.assertEqual(index.inhoud(), [])
        self.assertEqual(index.totaal()["aantal"], 0)


class RapportEnControleTest(unittest.TestCase):
    def setUp(self) -> None:
        self.map = Path(tempfile.mkdtemp())

    def test_opslagrapport_per_maand_rekent_groei_uit(self) -> None:
        uit = opslag_archief.opslagrapport_per_maand([
            {"datum": "2026-11-05", "klant": "K", "productie": "P0", "bytes": 100},
            {"datum": "2026-12-05", "klant": "K", "productie": "P1", "bytes": 400},
            {"datum": "2026-12-06", "klant": "L", "productie": "P2", "bytes": 300},
        ], maand="2026-12")
        self.assertEqual(uit["totaal_bytes"], 700)
        self.assertEqual(uit["per_klant"], {"K": 400, "L": 300})
        self.assertEqual(uit["groei_per_klant"]["K"], 300)

    def test_opslagrapport_schrijft_een_bestand(self) -> None:
        uit = opslag_archief.opslagrapport_per_maand(
            [{"datum": "2026-12-01", "klant": "K", "productie": "P", "bytes": 10}],
            maand="2026-12", pad=self.map / "rapport.txt")
        self.assertTrue(Path(uit["rapport_pad"]).is_file())

    def test_opslagrapport_weigert_een_verkeerde_maand(self) -> None:
        with self.assertRaises(opslag_archief.OpslagError):
            opslag_archief.opslagrapport_per_maand([], maand="december")

    def test_monitor_behuizingen_wijst_de_verdachte_aan(self) -> None:
        uit = opslag_archief.monitor_behuizingen([
            {"behuizing": "goed", "verbinding": "usb", "fouten": 0},
            {"behuizing": "goed", "verbinding": "usb", "fouten": 1},
            {"behuizing": "slecht", "verbinding": "thunderbolt", "fouten": 5,
             "herverbindingen": 2},
        ])
        self.assertEqual(uit["verdacht"], ["slecht"])
        self.assertIn("slecht", uit["tekst"])

    def test_controle_na_een_jaar_wijst_de_oude_kopieen_aan(self) -> None:
        uit = opslag_archief.controle_na_een_jaar([
            {"productie": "P1", "laatste_controle": "2024-12-01"},
            {"productie": "P2", "laatste_controle": "2026-12-01"},
        ], nu=date(2026, 12, 14))
        self.assertEqual([r["productie"] for r in uit["aan_de_beurt"]], ["P1"])
        self.assertEqual([r["productie"] for r in uit["op_tijd"]], ["P2"])

    def test_controle_na_een_jaar_weigert_een_verkeerd_interval(self) -> None:
        with self.assertRaises(opslag_archief.OpslagError):
            opslag_archief.controle_na_een_jaar([], jaren=0)


class ArchieflagenEnLettersTest(unittest.TestCase):
    def test_kies_archieflaag_op_grond_van_onbekeken_dagen(self) -> None:
        self.assertEqual(opslag_archief.kies_archieflaag(30)["laag"], "warm")
        self.assertEqual(opslag_archief.kies_archieflaag(200)["laag"], "koud")
        self.assertEqual(opslag_archief.kies_archieflaag(400)["laag"], "offsite")

    def test_kritieke_partij_gaat_altijd_offsite(self) -> None:
        uit = opslag_archief.kies_archieflaag(1, kritiek=True)
        self.assertEqual(uit["laag"], "offsite")

    def test_archieflaag_onbekend_weigert(self) -> None:
        with self.assertRaises(opslag_archief.OpslagError):
            opslag_archief.archieflaag("heet")

    def test_stationsletters_zijn_vast_en_uniek(self) -> None:
        uit = opslag_archief.stationsletter_toewijzen([
            {"label": "SSD-A"}, {"label": "SSD-B", "station": "V"}])
        self.assertEqual(uit["toewijzing"]["SSD-A"], "S")
        self.assertEqual(uit["toewijzing"]["SSD-B"], "V")

    def test_stationsletters_weigeren_een_dubbele_letter(self) -> None:
        with self.assertRaises(opslag_archief.OpslagError):
            opslag_archief.stationsletter_toewijzen([
                {"label": "A", "station": "S"}, {"label": "B", "station": "S"}])


class BeschrijfTest(unittest.TestCase):
    def test_beschrijf_toont_alle_opties_van_de_groep(self) -> None:
        tekst = opslag_archief.beschrijf()
        for optie, titel, _ in opslag_archief.OPTIES:
            self.assertIn(str(optie), tekst)
        self.assertIn("Archieflagen", tekst)

    def test_alle_opties_hebben_een_functie(self) -> None:
        for _, _, functienaam in opslag_archief.OPTIES:
            self.assertTrue(hasattr(opslag_archief, functienaam.split(".")[0]),
                            f"{functienaam} ontbreekt")


if __name__ == "__main__":
    unittest.main()


class ReserveschijfTest(unittest.TestCase):
    """500-boek 315 — een geteste schijf op voorraad."""

    def test_fris_geteste_reserve_wordt_gekozen(self) -> None:
        uit = opslag_archief.reserveschijf([
            {"naam": "SSD-1", "reserve": True, "laatste_test": "2026-11-01", "getest_ok": True},
            {"naam": "SSD-2", "reserve": True, "laatste_test": "2026-06-01", "getest_ok": True},
        ], nu="2026-12-16")
        self.assertEqual(uit["gekozen"], "SSD-1")

    def test_te_oude_test_is_geen_reserve(self) -> None:
        uit = opslag_archief.reserveschijf([
            {"naam": "SSD-1", "reserve": True, "laatste_test": "2025-01-01", "getest_ok": True},
        ], nu="2026-12-16", max_leeftijd_dagen=180)
        self.assertIsNone(uit["gekozen"])
        self.assertEqual(len(uit["verouderd"]), 1)
        self.assertIn("grens is 180", uit["verouderd"][0]["reden"])

    def test_niet_als_reserve_geregistreerde_schijf_telt_niet_mee(self) -> None:
        uit = opslag_archief.reserveschijf([
            {"naam": "SSD-1", "laatste_test": "2026-12-01", "getest_ok": True},
        ], nu="2026-12-16")
        self.assertIsNone(uit["gekozen"])
        self.assertEqual(uit["reserves"], 0)

    def test_mislukte_test_wordt_gemeld(self) -> None:
        uit = opslag_archief.reserveschijf([
            {"naam": "SSD-1", "reserve": True, "laatste_test": "2026-12-01", "getest_ok": False},
        ], nu="2026-12-16")
        self.assertIsNone(uit["gekozen"])
        self.assertIn("niet geslaagd", uit["verouderd"][0]["reden"])

    def test_zonder_schijven_weigert_hij(self) -> None:
        with self.assertRaises(opslag_archief.OpslagError):
            opslag_archief.reserveschijf([])
