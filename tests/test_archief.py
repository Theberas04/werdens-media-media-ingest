"""Tests voor groep V (500-boek 422-440): archivering en bewaring."""
from __future__ import annotations

import tempfile
import unittest
from datetime import date, datetime
from pathlib import Path

from opslag import archief
from opslag.archief import Archiefbeleid, Cloudarchief


class CloudarchiefTest(unittest.TestCase):
    """422 — de archiefopdracht opbouwen en bijhouden wat er al staat."""

    def setUp(self) -> None:
        self.map = Path(tempfile.mkdtemp())
        self.archief = Cloudarchief(self.map / "register.jsonl")

    def test_eerste_opdracht_neemt_alles_mee(self) -> None:
        opdracht = archief.bouw_archiefopdracht(
            {"project": "Bruiloft Jansen",
             "bestanden": [{"naam": "a.mov", "grootte": 100}, {"naam": "b.mov", "grootte": 50}]},
            bestemming="Backblaze B2", archief=self.archief)
        self.assertEqual(opdracht["aantal_nieuw"], 2)
        self.assertEqual(opdracht["grootte_nieuw"], 150)
        self.assertEqual(opdracht["overgeslagen"], [])

    def test_wat_al_in_het_archief_staat_gaat_niet_nog_eens(self) -> None:
        self.archief.noteer(sleutel="Bruiloft Jansen/a.mov", project="Bruiloft Jansen",
                            grootte=100, bestemming="Backblaze B2")
        opdracht = archief.bouw_archiefopdracht(
            {"project": "Bruiloft Jansen",
             "bestanden": [{"naam": "a.mov", "grootte": 100}, {"naam": "b.mov", "grootte": 50}]},
            bestemming="Backblaze B2", archief=self.archief)
        self.assertEqual(opdracht["aantal_nieuw"], 1)
        self.assertEqual(opdracht["aantal_overgeslagen"], 1)
        self.assertEqual([b["naam"] for b in opdracht["nieuw"]], ["b.mov"])
        self.assertEqual(opdracht["grootte_nieuw"], 50)

    def test_alles_al_aanwezig_geeft_niets_te_doen(self) -> None:
        self.archief.noteer(sleutel="P/a", project="P", grootte=1)
        opdracht = archief.bouw_archiefopdracht(
            {"project": "P", "bestanden": [{"naam": "a", "grootte": 1}]},
            bestemming="Wasabi", archief=self.archief)
        self.assertEqual(opdracht["aantal_nieuw"], 0)
        self.assertIn("Niets te doen", opdracht["tekst"])

    def test_zonder_register_gaat_alles_mee_en_zegt_dat(self) -> None:
        opdracht = archief.bouw_archiefopdracht(
            {"project": "P", "bestanden": [{"naam": "a", "grootte": 1}]}, bestemming="Wasabi")
        self.assertEqual(opdracht["aantal_overgeslagen"], 0)
        self.assertIn("geen register", opdracht["tekst"])

    def test_een_opdracht_zonder_project_weigert(self) -> None:
        with self.assertRaises(archief.ArchiefError):
            archief.bouw_archiefopdracht({"bestanden": []}, bestemming="Wasabi")

    def test_verwerken_schrijft_de_nieuwe_bestanden_in_het_register(self) -> None:
        opdracht = archief.bouw_archiefopdracht(
            {"project": "P", "bestanden": [{"naam": "a", "grootte": 10},
                                           {"naam": "b", "grootte": 20}]},
            bestemming="Wasabi", archief=self.archief)
        resultaat = archief.verwerk_archiefopdracht(opdracht, self.archief)
        self.assertEqual(resultaat["genoteerd"], 2)
        self.assertTrue(self.archief.staat_al("P/a"))
        self.assertTrue(self.archief.staat_al("P/b"))
        self.assertEqual(self.archief.totaal()["aantal"], 2)
        self.assertEqual(self.archief.totaal()["grootte"], 30)

    def test_een_tweede_opdracht_na_verwerken_is_leeg(self) -> None:
        partij = {"project": "P", "bestanden": [{"naam": "a", "grootte": 10}]}
        eerste = archief.bouw_archiefopdracht(partij, bestemming="Wasabi", archief=self.archief)
        archief.verwerk_archiefopdracht(eerste, self.archief)
        tweede = archief.bouw_archiefopdracht(partij, bestemming="Wasabi", archief=self.archief)
        self.assertEqual(tweede["aantal_nieuw"], 0)

    def test_een_half_geschreven_regel_maakt_de_rest_niet_onleesbaar(self) -> None:
        pad = self.map / "register.jsonl"
        reg = Cloudarchief(pad)
        reg.noteer(sleutel="P/a", project="P", grootte=10)
        with pad.open("a", encoding="utf-8") as uit:
            uit.write('{"sleutel": "P/half')
        reg.noteer(sleutel="P/b", project="P", grootte=20)
        self.assertTrue(reg.staat_al("P/a"))
        self.assertTrue(reg.staat_al("P/b"))
        self.assertEqual(reg.totaal()["aantal"], 2)

    def test_archiefbestemming_gebruikt_de_dienstentabel(self) -> None:
        uit = archief.archiefbestemming("Microsoft OneDrive")
        self.assertEqual(uit["naam"], "Microsoft OneDrive")
        self.assertIn("transport", uit)


class ArchieflabelTest(unittest.TestCase):
    """432 — het etiket wordt echt opgemaakt."""

    def test_label_bevat_de_vaste_gegevens(self) -> None:
        label = archief.archieflabel("Bruiloft Jansen", "Familie Jansen",
                                     datum="2026-03-01", termijn_jaren=5)
        self.assertEqual(label["project"], "Bruiloft Jansen")
        self.assertEqual(label["klant"], "Familie Jansen")
        self.assertEqual(label["datum"], "2026-03-01")
        self.assertEqual(label["bewaartermijn"], "5 jaar")
        self.assertEqual(label["bewaar_tot"], "2031-03-01")
        self.assertIn("Bruiloft Jansen", label["tekst"])
        self.assertIn("2031-03-01", label["tekst"])

    def test_onbeperkte_termijn_geeft_geen_einddatum(self) -> None:
        label = archief.archieflabel("Erfgoed", "Gemeente", datum=date(2026, 1, 1),
                                     termijn_jaren=None)
        self.assertEqual(label["bewaartermijn"], "onbeperkt")
        self.assertEqual(label["bewaar_tot"], "")
        self.assertIn("onbeperkt", label["tekst"])

    def test_29_februari_schuift_netjes_naar_28(self) -> None:
        label = archief.archieflabel("P", "K", datum="2024-02-29", termijn_jaren=1)
        self.assertEqual(label["bewaar_tot"], "2025-02-28")

    def test_negatieve_termijn_weigert(self) -> None:
        with self.assertRaises(archief.ArchiefError):
            archief.archieflabel("P", "K", datum="2026-01-01", termijn_jaren=-1)

    def test_een_geen_datum_weigert(self) -> None:
        with self.assertRaises(archief.ArchiefError):
            archief.archieflabel("P", "K", datum="gisteren", termijn_jaren=1)

    def test_label_wordt_als_bestand_weggeschreven(self) -> None:
        map_ = Path(tempfile.mkdtemp())
        label = archief.archieflabel("P", "K", datum="2026-01-01", termijn_jaren=3)
        pad = archief.schrijf_label(label, map_ / "etiket.txt")
        self.assertTrue(pad.is_file())
        self.assertIn("ARCHIEVENVELOP", pad.read_text(encoding="utf-8"))


class JuridischeBewaringTest(unittest.TestCase):
    """433 — de bewaarplicht toetsen en de einddatum uitrekenen."""

    def test_bekende_soorten_hebben_een_termijn(self) -> None:
        self.assertEqual(archief.bewaartermijn("boekhouding"), 7)
        self.assertEqual(archief.bewaartermijn("overeenkomst"), 10)
        self.assertIsNone(archief.bewaartermijn("erfgoed"))

    def test_onbekende_soort_weigert(self) -> None:
        with self.assertRaises(archief.ArchiefError):
            archief.bewaartermijn("raadselachtig")

    def test_bewaarplicht_rekent_de_einddatum_uit(self) -> None:
        uit = archief.juridische_bewaarplicht("factuur", vanaf="2026-01-15",
                                              nu="2026-12-16")
        self.assertEqual(uit["bewaar_tot"], "2033-01-15")
        self.assertFalse(uit["mag_weg"])

    def test_verstreken_termijn_mag_weg(self) -> None:
        uit = archief.juridische_bewaarplicht("factuur", vanaf="2015-01-01",
                                              nu="2026-12-16")
        self.assertTrue(uit["mag_weg"])
        self.assertIn("mag weg", uit["tekst"])

    def test_onbeperkte_bewaring_mag_nooit_weg(self) -> None:
        uit = archief.juridische_bewaarplicht("erfgoed", vanaf="1900-01-01", nu="2026-12-16")
        self.assertIsNone(uit["jaren"])
        self.assertFalse(uit["mag_weg"])
        self.assertIn("onbeperkt", uit["tekst"])

    def test_mag_verwijderd_worden_gebruikt_soort_en_datum(self) -> None:
        partij = {"soort": "boekhouding", "archiefdatum": "2010-01-01"}
        uit = archief.mag_verwijderd_worden(partij, nu="2026-12-16")
        self.assertTrue(uit["mag_weg"])
        leeg = archief.mag_verwijderd_worden({"soort": "boekhouding"}, nu="2026-12-16")
        self.assertFalse(leeg["mag_weg"])
        self.assertIn("niet te toetsen", leeg["tekst"])


class EindeProjectTest(unittest.TestCase):
    """434 — netjes afsluiten na controle of alles er is."""

    def test_openstaand_noodzakelijk_punt_houdt_tegen(self) -> None:
        controle = archief.einde_project_controle({
            "ruwe_opname": True, "montage": True, "oplevering": True,
            "toestemming": True, "eindfactuur": False})
        self.assertFalse(controle["klaar"])
        self.assertIn("eindfactuur", controle["ontbreekt"])

    def test_alle_noodzakelijke_punten_gedaan_is_klaar(self) -> None:
        controle = archief.einde_project_controle({
            "ruwe_opname": True, "montage": True, "oplevering": True,
            "toestemming": True, "eindfactuur": True})
        self.assertTrue(controle["klaar"])
        self.assertEqual(controle["ontbreekt"], [])

    def test_optioneel_punt_ontbreken_houdt_niet_tegen(self) -> None:
        controle = archief.einde_project_controle({
            "aanwezig": {"ruwe_opname": True, "montage": True, "oplevering": True,
                         "toestemming": True, "eindfactuur": True, "labels": False}})
        self.assertTrue(controle["klaar"])
        self.assertIn("labels", [p["sleutel"] for p in controle["punten"] if not p["gedaan"]])

    def test_onvolledig_project_maakt_niets_op(self) -> None:
        uit = archief.einde_project_archivering(
            {"project": "Bruiloft", "ruwe_opname": True, "eindfactuur": False},
            klant="Familie Jansen")
        self.assertFalse(uit["klaar"])
        self.assertIsNone(uit["label"])
        self.assertIsNone(uit["opdracht"])

    def test_compleet_project_levert_label_en_opdracht(self) -> None:
        map_ = Path(tempfile.mkdtemp())
        register = Cloudarchief(map_ / "register.jsonl")
        uit = archief.einde_project_archivering(
            {"project": "Bruiloft", "klant": "Familie Jansen", "datum": "2026-03-01",
             "termijn_jaren": 5, "bestanden": [{"naam": "film.mov", "grootte": 900}],
             "ruwe_opname": True, "montage": True, "oplevering": True,
             "toestemming": True, "eindfactuur": True},
            klant="Familie Jansen", bestemming="Backblaze B2", archief=register)
        self.assertTrue(uit["klaar"])
        self.assertIsNotNone(uit["label"])
        self.assertEqual(uit["label"]["klant"], "Familie Jansen")
        self.assertEqual(uit["opdracht"]["aantal_nieuw"], 1)


class ArchiefrapportTest(unittest.TestCase):
    """437 — het rapport op grond van wat er staat."""

    def setUp(self) -> None:
        self.partijen = [
            {"project": "A", "soort": "beeldmateriaal", "grootte": 2_000, "bewaar_tot": "2030-01-01"},
            {"project": "B", "soort": "boekhouding", "grootte": 1_000, "bewaar_tot": "2020-01-01"},
            {"project": "C", "soort": "erfgoed", "grootte": 3_000, "bewaar_tot": ""},
        ]

    def test_rapport_telt_en_verdeelt(self) -> None:
        uit = archief.archiefrapport(self.partijen, nu="2026-12-16")
        self.assertEqual(uit["aantal"], 3)
        self.assertEqual(uit["grootte"], 6_000)
        self.assertEqual(uit["per_soort"]["boekhouding"], 1)

    def test_rapport_wijst_de_verlopen_partij_aan(self) -> None:
        uit = archief.archiefrapport(self.partijen, nu="2026-12-16")
        self.assertIn("B", uit["verlopen"])
        self.assertIn("C", uit["onbeperkt"])

    def test_leeg_archief_geeft_een_rustig_rapport(self) -> None:
        uit = archief.archiefrapport([], nu="2026-12-16")
        self.assertEqual(uit["aantal"], 0)
        self.assertEqual(uit["verlopen"], [])


class ArchiefmeldingTest(unittest.TestCase):
    """438 — de melding op grond van wat er staat."""

    def test_verlopen_partij_wordt_gemeld(self) -> None:
        uit = archief.archiefmelding(
            [{"project": "B", "bewaar_tot": "2020-01-01"}], nu="2026-12-16")
        self.assertTrue(uit["dringend"])
        self.assertEqual(uit["verlopen"][0]["project"], "B")

    def test_bijna_verlopen_valt_binnen_de_termijn(self) -> None:
        uit = archief.archiefmelding(
            [{"project": "A", "bewaar_tot": "2027-01-15"}], nu="2026-12-16",
            waarschuw_binnen_dagen=90)
        self.assertTrue(uit["dringend"])
        self.assertEqual(uit["bijna_verlopen"][0]["project"], "A")

    def test_onbeperkt_en_ver_weg_geven_geen_melding(self) -> None:
        uit = archief.archiefmelding(
            [{"project": "C", "bewaar_tot": ""}, {"project": "D", "bewaar_tot": "2035-01-01"}],
            nu="2026-12-16")
        self.assertFalse(uit["dringend"])
        self.assertIn("Niets aan de hand", uit["tekst"])


class ArchiefruimteTest(unittest.TestCase):
    """439 — de ruimte bijhouden en waarschuwen."""

    def test_ruime_kast_meldt_ruim(self) -> None:
        uit = archief.archiefruimte(100, 1000)
        self.assertEqual(uit["stand"], "ruim")
        self.assertEqual(uit["vrij"], 900)

    def test_bijna_vol_waarschuwt(self) -> None:
        uit = archief.archiefruimte(850, 1000)
        self.assertEqual(uit["stand"], "waarschuwen")

    def test_vol_is_kritiek(self) -> None:
        uit = archief.archiefruimte(980, 1000)
        self.assertEqual(uit["stand"], "kritiek")
        self.assertIn("Kritiek", uit["tekst"])

    def test_even_vol_geeft_geen_negatieve_vrije_ruimte(self) -> None:
        uit = archief.archiefruimte(1200, 1000)
        self.assertEqual(uit["vrij"], 0)

    def test_capaciteit_nul_weigert(self) -> None:
        with self.assertRaises(archief.ArchiefError):
            archief.archiefruimte(0, 0)


class ArchiefbeleidTest(unittest.TestCase):
    """440 — het beleid en de toets erop."""

    def test_standaardtermijnen_liggen_vast(self) -> None:
        beleid = Archiefbeleid()
        self.assertEqual(beleid.termijn("boekhouding"), 7)
        self.assertIsNone(beleid.termijn("erfgoed"))
        self.assertIsNone(beleid.termijn("onbekend"))

    def test_partij_binnen_de_termijn_voldoet(self) -> None:
        beleid = Archiefbeleid()
        uit = beleid.toets({"soort": "boekhouding", "archiefdatum": "2024-01-01"},
                           nu="2026-12-16")
        self.assertTrue(uit["voldoet"])
        self.assertEqual(uit["bewaar_tot"], "2031-01-01")

    def test_partij_voorbij_de_termijn_voldoet_niet(self) -> None:
        beleid = Archiefbeleid()
        uit = beleid.toets({"soort": "boekhouding", "archiefdatum": "2010-01-01"},
                           nu="2026-12-16")
        self.assertFalse(uit["voldoet"])

    def test_onbekende_soort_voldoet_niet_met_uitleg(self) -> None:
        beleid = Archiefbeleid()
        uit = beleid.toets({"soort": "onbekend", "archiefdatum": "2026-01-01"},
                          nu="2026-12-16")
        self.assertFalse(uit["voldoet"])
        self.assertIn("Geen termijn vastgelegd", uit["tekst"])

    def test_een_eigen_termijn_vastleggen(self) -> None:
        beleid = Archiefbeleid({"beeldmateriaal": 2})
        beleid.vastleggen("klantmateriaal", 15)
        self.assertEqual(beleid.termijn("klantmateriaal"), 15)
        uit = beleid.toets({"soort": "klantmateriaal", "archiefdatum": "2020-01-01"},
                          nu="2026-12-16")
        self.assertTrue(uit["voldoet"])
        self.assertIn("voldoet, bewaren tot 2035-01-01", uit["tekst"])

    def test_negatieve_eigen_termijn_weigert(self) -> None:
        with self.assertRaises(archief.ArchiefError):
            Archiefbeleid().vastleggen("iets", -2)

    def test_onbeperkte_bewaring_voldoet_altijd(self) -> None:
        beleid = Archiefbeleid()
        uit = beleid.toets({"soort": "erfgoed", "archiefdatum": "1900-01-01"},
                           nu="2026-12-16")
        self.assertTrue(uit["voldoet"])


class BeschrijfTest(unittest.TestCase):
    def test_beschrijf_toont_de_acht_opties(self) -> None:
        tekst = archief.beschrijf()
        for optie in (422, 432, 433, 434, 437, 438, 439, 440):
            self.assertIn(str(optie), tekst)
        self.assertEqual(len(archief.OPTIES), 8)
        self.assertIn("Archiefbeleid", tekst)
        self.assertIn("bouw_archiefopdracht", tekst)

    def test_beschrijf_noemt_de_bewaartermijnen(self) -> None:
        tekst = archief.beschrijf()
        self.assertIn("boekhouding", tekst)


if __name__ == "__main__":
    unittest.main()
