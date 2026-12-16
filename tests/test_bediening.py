"""Tests voor groep R (500-boek 341-360): gebruiksgemak en bediening."""
from __future__ import annotations

import csv
import tempfile
import unittest
from datetime import datetime
from pathlib import Path

from werkspoor import bediening
from werkspoor.bediening import OngedaanMaken


class SneltoetsenTest(unittest.TestCase):
    def test_toets_normaliseren_maakt_er_een_vorm_van(self) -> None:
        self.assertEqual(bediening.toets_normaliseren("ctrl+n"), "Ctrl+N")
        self.assertEqual(bediening.toets_normaliseren("shift+ctrl+z"), "Ctrl+Shift+Z")
        self.assertEqual(bediening.toets_normaliseren("F5"), "F5")

    def test_opdracht_voor_vertaalt_een_toetsaanslag(self) -> None:
        uit = bediening.opdracht_voor("ctrl+n")
        self.assertTrue(uit["gevonden"])
        self.assertEqual(uit["opdracht"], "nieuwe-import")
        self.assertIn("nieuwe-import", uit["tekst"])

    def test_opdracht_voor_onbekende_toets_raadt_niets(self) -> None:
        uit = bediening.opdracht_voor("Ctrl+Q")
        self.assertFalse(uit["gevonden"])
        self.assertIsNone(uit["opdracht"])
        self.assertIn("niet toegewezen", uit["tekst"])

    def test_sneltoetsen_meldt_dubbele_toetsen(self) -> None:
        uit = bediening.sneltoetsen({"Ctrl+N": "a", "ctrl+n": "b"})
        self.assertIn("Ctrl+N", uit["conflicten"])

    def test_sneltoetsen_zonder_dubbelen(self) -> None:
        uit = bediening.sneltoetsen()
        self.assertEqual(uit["conflicten"], {})
        self.assertEqual(uit["aantal"], len(bediening.SNELTOETSEN))


class ThemaTest(unittest.TestCase):
    def test_donkere_modus_is_een_woordenboek_met_kleuren_en_maten(self) -> None:
        thema = bediening.donkere_modus()
        for sleutel in ("achtergrond", "voorgrond", "accent", "lettergrootte", "knoppen_hoogte"):
            self.assertIn(sleutel, thema)
        self.assertEqual(thema["naam"], "donker")

    def test_lichte_modus_is_goed_leesbaar(self) -> None:
        thema = bediening.lichte_modus()
        self.assertTrue(thema["leesbaar"])
        self.assertGreaterEqual(thema["contrast_tekst"], bediening.CONTRAST_MINIMAAL)

    def test_contrast_tussen_zwart_en_wit_is_het_maximum(self) -> None:
        self.assertEqual(bediening.contrast("#000000", "#ffffff"), 21.0)

    def test_thema_controleren_wijst_te_weinig_contrast_aan(self) -> None:
        thema = {"naam": "flauw", "achtergrond": "#ffffff", "voorgrond": "#eeeeee",
                 "accent": "#dddddd", "waarschuwing": "#cccccc"}
        uit = bediening.thema_controleren(thema)
        self.assertFalse(uit["leesbaar"])

    def test_grote_letters_vergroot_letters_en_knoppen(self) -> None:
        basis = bediening.donkere_modus()
        groot = bediening.grote_letters(basis, factor=1.5)
        self.assertGreater(groot["lettergrootte"], basis["lettergrootte"])
        self.assertGreater(groot["knoppen_hoogte"], basis["knoppen_hoogte"])
        self.assertEqual(groot["naam"], "donker-groot")

    def test_grote_letters_weigert_een_onmogelijke_factor(self) -> None:
        with self.assertRaises(ValueError):
            bediening.grote_letters(factor=0)

    def test_kleurenblindvriendelijk_gebruikt_een_ander_palet(self) -> None:
        basis = bediening.lichte_modus()
        vriendelijk = bediening.kleurenblindvriendelijk(basis)
        self.assertEqual(vriendelijk["accent"], bediening.KLEURENBLIND_PALET["accent"])
        self.assertNotEqual(vriendelijk["accent"], basis["accent"])
        self.assertTrue(vriendelijk["leesbaar"])

    def test_kleur_naar_rgb_weigert_onzin(self) -> None:
        with self.assertRaises(ValueError):
            bediening.contrast("rood", "#ffffff")


class SpraakMuisAanraakTest(unittest.TestCase):
    def test_spraakopdracht_herkent_een_uitgesproken_opdracht(self) -> None:
        uit = bediening.spraakopdracht("Maak ongedaan!")
        self.assertTrue(uit["gevonden"])
        self.assertEqual(uit["opdracht"], "ongedaan-maken")

    def test_spraakopdracht_herkent_de_opdracht_in_een_langere_zin(self) -> None:
        uit = bediening.spraakopdracht("computer, maak een schermafdruk alsjeblieft")
        self.assertEqual(uit["opdracht"], "schermafdruk")

    def test_spraakopdracht_zegt_het_als_niets_herkend_wordt(self) -> None:
        uit = bediening.spraakopdracht("blauwe olifant")
        self.assertFalse(uit["gevonden"])
        self.assertIn("geen bekende opdracht", uit["tekst"])

    def test_aanraakdoel_keurt_een_kleine_knop_af(self) -> None:
        klein = bediening.aanraakdoel(20, 20)
        self.assertFalse(klein["groot_genoeg"])
        groot = bediening.aanraakdoel(48, 48)
        self.assertTrue(groot["groot_genoeg"])

    def test_aanraakbediening_noemt_de_te_kleine_knoppen(self) -> None:
        uit = bediening.aanraakbediening([
            {"naam": "OK", "breedte": 60, "hoogte": 48},
            {"naam": "sluit", "breedte": 18, "hoogte": 18},
        ])
        self.assertEqual(uit["te_klein"], ["sluit"])
        self.assertFalse(uit["geschikt"])

    def test_muisbediening_geeft_een_toetsalternatief(self) -> None:
        uit = bediening.muisbediening("rechts")
        self.assertEqual(uit["actie"], "contextmenu")
        self.assertEqual(uit["toetsalternatief"], "Menutoets")

    def test_muisbediening_op_onbekende_handeling(self) -> None:
        self.assertFalse(bediening.muisbediening("knippen")["gevonden"])

    def test_toetsenbordnavigatie_wijst_de_valstrik_aan(self) -> None:
        uit = bediening.toetsenbordnavigatie([
            {"naam": "eerste", "volgorde": 1},
            {"naam": "vast", "volgorde": 2, "uitweg": False},
            {"naam": "verborgen", "volgorde": 3, "verborgen": True},
        ])
        self.assertEqual(uit["volgorde"], ["eerste", "vast"])
        self.assertEqual(uit["valstrikken"], ["vast"])
        self.assertFalse(uit["vrij"])

    def test_toetsenbordnavigatie_zonder_valstrikken_is_vrij(self) -> None:
        uit = bediening.toetsenbordnavigatie([{"naam": "a"}, {"naam": "b"}])
        self.assertTrue(uit["vrij"])


class VoortgangTest(unittest.TestCase):
    def test_voortgangsbalk_rekent_het_percentage_uit(self) -> None:
        uit = bediening.voortgangsbalk(3, 4, breedte=10)
        self.assertEqual(uit["percentage"], 75.0)
        self.assertEqual(len(uit["balk"]), 10)
        self.assertFalse(uit["klaar"])

    def test_voortgangsbalk_is_klaar_aan_het_eind(self) -> None:
        self.assertTrue(bediening.voortgangsbalk(4, 4)["klaar"])

    def test_voortgangsbalk_weigert_een_totaal_van_nul(self) -> None:
        with self.assertRaises(ValueError):
            bediening.voortgangsbalk(0, 0)

    def test_voortgang_per_bestand_leidt_de_status_af(self) -> None:
        uit = bediening.voortgang_per_bestand([
            {"naam": "A", "bytes": 100, "verwerkt": 100},
            {"naam": "B", "bytes": 100, "verwerkt": 50},
            {"naam": "C", "bytes": 100, "verwerkt": 0},
        ])
        statussen = {b["naam"]: b["status"] for b in uit["bestanden"]}
        self.assertEqual(statussen, {"A": "klaar", "B": "bezig", "C": "wacht"})
        self.assertEqual(uit["verwerkt_bytes"], 150)
        self.assertEqual(uit["percentage"], 50.0)

    def test_pictogram_gebruikt_tekst_als_terugval(self) -> None:
        uit = bediening.pictogram("opslaan", beschikbaar=set())
        self.assertIsNone(uit["pictogram"])
        self.assertEqual(uit["terugval"], "opslaan")

    def test_pictogram_geeft_het_teken_als_het_er_is(self) -> None:
        uit = bediening.pictogram("importeren", beschikbaar={"⬇"})
        self.assertEqual(uit["pictogram"], "⬇")

    def test_pictogram_voor_onbekende_opdracht(self) -> None:
        self.assertIsNone(bediening.pictogram("zweven")["pictogram"])


class UitlegTest(unittest.TestCase):
    def test_uitleg_geeft_uitleg_per_scherm(self) -> None:
        uit = bediening.uitleg("import")
        self.assertTrue(uit["gevonden"])
        self.assertIn("camerakaart", uit["tekst"])

    def test_uitleg_zegt_het_als_een_scherm_ontbreekt(self) -> None:
        uit = bediening.uitleg("onbekend-scherm")
        self.assertFalse(uit["gevonden"])
        self.assertIn("nog geen uitleg", uit["tekst"])

    def test_eerste_keer_uitleg_loopt_de_stappen_af(self) -> None:
        uit = bediening.eerste_keer_uitleg()
        self.assertEqual(uit["aantal"], len(bediening.RONDLEIDING))
        self.assertEqual(uit["volgende"], bediening.RONDLEIDING[0])
        self.assertFalse(uit["klaar"])

    def test_eerste_keer_uitleg_met_het_eerste_gedaan(self) -> None:
        uit = bediening.eerste_keer_uitleg({bediening.RONDLEIDING[0]})
        self.assertEqual(uit["gedaan"], 1)
        self.assertEqual(uit["volgende"], bediening.RONDLEIDING[1])

    def test_eerste_keer_uitleg_is_klaar_als_alles_gedaan_is(self) -> None:
        uit = bediening.eerste_keer_uitleg(set(bediening.RONDLEIDING))
        self.assertTrue(uit["klaar"])
        self.assertIsNone(uit["volgende"])

    def test_gewone_taal_vertaalt_een_bekende_fout(self) -> None:
        fout = PermissionError("[Errno 13] Permission denied")
        uit = bediening.gewone_taal(fout)
        self.assertTrue(uit["herkend"])
        self.assertIn("rechten", uit["gewoon"])
        self.assertTrue(uit["advies"])

    def test_gewone_taal_herkent_op_de_tekst_als_soort_onbekend_is(self) -> None:
        uit = bediening.gewone_taal("RuntimeError: TimeoutError bij het lezen")
        self.assertTrue(uit["herkend"])
        self.assertIn("antwoord", uit["gewoon"])

    def test_gewone_taal_verzint_niets_bij_een_onbekende_fout(self) -> None:
        uit = bediening.gewone_taal("KaboutersError: iets geheel nieuws")
        self.assertFalse(uit["herkend"])
        self.assertIn("KaboutersError", uit["ruw"])


class TerugDoenTest(unittest.TestCase):
    def test_ongedaan_maken_draait_een_wijziging_terug(self) -> None:
        stapel = OngedaanMaken({"kleur": "blauw"})
        stapel.wijzig("kleur", "rood")
        self.assertEqual(stapel.toestand["kleur"], "rood")
        stapel.maak_ongedaan()
        self.assertEqual(stapel.toestand["kleur"], "blauw")
        self.assertEqual(stapel.diepte(), 0)

    def test_ongedaan_maken_haalt_een_nieuwe_sleutel_weg(self) -> None:
        stapel = OngedaanMaken()
        stapel.wijzig("nieuw", 1)
        stapel.maak_ongedaan()
        self.assertNotIn("nieuw", stapel.toestand)

    def test_opnieuw_doet_de_handeling_weer(self) -> None:
        stapel = OngedaanMaken({"x": 1})
        stapel.wijzig("x", 2)
        stapel.maak_ongedaan()
        stapel.opnieuw()
        self.assertEqual(stapel.toestand["x"], 2)

    def test_niets_terug_te_draaien_geeft_niets(self) -> None:
        self.assertIsNone(OngedaanMaken().maak_ongedaan())
        self.assertIsNone(OngedaanMaken().opnieuw())

    def test_een_nieuwe_wijziging_maakt_opnieuw_ongeldig(self) -> None:
        stapel = OngedaanMaken({"x": 1})
        stapel.wijzig("x", 2)
        stapel.maak_ongedaan()
        stapel.wijzig("x", 3)
        self.assertIsNone(stapel.opnieuw())

    def test_bevestigingsvenster_vraagt_bij_een_gevaarlijke_handeling(self) -> None:
        uit = bediening.bevestigingsvenster("verwijderen")
        self.assertTrue(uit["nodig"])
        self.assertTrue(uit["onomkeerbaar"])
        self.assertIn("verwijderen", uit["vraag"])

    def test_bevestigingsvenster_bij_een_groot_aantal(self) -> None:
        uit = bediening.bevestigingsvenster("kopiëren", aantal=10)
        self.assertTrue(uit["nodig"])
        self.assertFalse(uit["onomkeerbaar"])

    def test_bevestigingsvenster_zonder_gevaar_gaat_door(self) -> None:
        uit = bediening.bevestigingsvenster("vernieuwen")
        self.assertFalse(uit["nodig"])
        self.assertIn("zonder vragen", uit["tekst"])


class VastleggenTest(unittest.TestCase):
    def setUp(self) -> None:
        self.map = Path(tempfile.mkdtemp())

    def test_schermafdruk_maakt_een_veilige_naam(self) -> None:
        uit = bediening.schermafdruk_maken("Import / kaart 3", map_=self.map,
                                           nu=datetime(2026, 12, 16, 14, 30, 0))
        self.assertTrue(uit["naam"].endswith("20261216-143000.png"))
        self.assertNotIn("/", uit["naam"])
        self.assertNotIn(" ", uit["naam"])
        self.assertTrue(uit["uniek"])

    def test_schermafdruk_maakt_de_map_aan(self) -> None:
        doel = self.map / "nog-niet-bestaand"
        uit = bediening.schermafdruk_maken("venster", map_=doel)
        self.assertTrue(Path(uit["map"]).is_dir())

    def test_schermafdruk_maakt_een_tweede_naam_uniek(self) -> None:
        moment = datetime(2026, 12, 16, 14, 30, 0)
        eerste = bediening.schermafdruk_maken("venster", map_=self.map, nu=moment)
        Path(eerste["pad"]).write_bytes(b"x")
        tweede = bediening.schermafdruk_maken("venster", map_=self.map, nu=moment)
        self.assertNotEqual(tweede["naam"], eerste["naam"])
        self.assertNotEqual(tweede["pad"], eerste["pad"])

    def test_logboek_exporteren_schrijft_echte_csv(self) -> None:
        pad = self.map / "logboek.csv"
        uit = bediening.logboek_exporteren([
            {"datum": "2026-12-16", "wat": "import"},
            {"datum": "2026-12-16", "wat": "export", "wie": "Tom"},
        ], pad)
        self.assertTrue(pad.is_file())
        self.assertEqual(uit["rijen"], 2)
        with pad.open(encoding="utf-8", newline="") as inp:
            rijen = list(csv.DictReader(inp))
        self.assertEqual(len(rijen), 2)
        self.assertEqual(rijen[1]["wie"], "Tom")
        self.assertEqual(rijen[0]["wie"], "")

    def test_logboek_exporteren_kan_kolommen_vastzetten(self) -> None:
        pad = self.map / "logboek.csv"
        bediening.logboek_exporteren([{"b": 2, "a": 1}], pad, kolommen=["a", "b"])
        with pad.open(encoding="utf-8", newline="") as inp:
            kop = inp.readline().strip()
        self.assertEqual(kop, "a,b")

    def test_beschrijf_noemt_de_opties_en_de_functies(self) -> None:
        tekst = bediening.beschrijf()
        for nummer in (341, 345, 357, 360):
            self.assertIn(str(nummer), tekst)
        self.assertIn("opdracht_voor", tekst)
        self.assertIn("logboek_exporteren", tekst)


if __name__ == "__main__":
    unittest.main()
