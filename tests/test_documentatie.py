"""Tests voor groep EU (zesde optieboek 2961-2980): documentatie en opleiding.

Per optie één test. Waar een functie niets kan bepalen hoort de uitkomst
"niet vast te stellen" te zijn met een reden in plaats van een gegokte waarde; dat
wordt per functie nagegaan. De oefenomgeving (2965) en de oefendraaidag (2974)
schrijven alleen in een tijdelijke map.
"""
from __future__ import annotations

import tempfile
import unittest
from pathlib import Path

from applicatie import accounts, documentatie
from naslag import opleiding


class NummeringTest(unittest.TestCase):
    def test_de_groep_beslaat_de_nummers_2961_tot_en_met_2980(self):
        nummers = [nummer for nummer, _titel, _functie in documentatie.OPTIES]
        self.assertEqual(nummers, list(range(2961, 2981)))
        self.assertEqual(len(documentatie.OPTIES), 20)

    def test_elke_optie_verwijst_naar_een_echte_functie(self):
        for _nummer, _titel, functie in documentatie.OPTIES:
            self.assertTrue(callable(getattr(documentatie, functie)), functie)


class UitlegTest(unittest.TestCase):
    def test_ingebouwde_uitleg_volgt_de_echte_schermen(self):
        uit = documentatie.ingebouwde_uitleg("ingest")
        self.assertEqual(uit["nummer"], 2961)
        self.assertEqual(uit["status"], "goed")
        self.assertTrue(uit["uitleg"])
        self.assertEqual(uit["reden"], "")
        self.assertTrue(uit["bewijs"])

    def test_ingebouwde_uitleg_onbekend_blijft_onbekend(self):
        uit = documentatie.ingebouwde_uitleg("bestaat-niet")
        self.assertEqual(uit["status"], "niet vast te stellen")
        self.assertTrue(uit["reden"])

    def test_interactieve_rondleiding_volgt_de_stappen(self):
        uit = documentatie.interactieve_rondleiding()
        self.assertEqual(uit["nummer"], 2962)
        self.assertEqual(len(uit["stappen"]), len(documentatie.bediening.RONDLEIDING))
        self.assertFalse(uit["klaar"])
        self.assertTrue(uit["volgende"])

    def test_interactieve_rondleiding_is_klaar_als_alles_gedaan_is(self):
        uit = documentatie.interactieve_rondleiding(documentatie.bediening.RONDLEIDING)
        self.assertTrue(uit["klaar"])
        self.assertEqual(uit["reden"], "")


class VideoTest(unittest.TestCase):
    def test_video_uitleg_verwijst_naar_een_echt_bestand(self):
        uit = documentatie.video_uitleg("ingest")
        self.assertEqual(uit["nummer"], 2963)
        self.assertEqual(uit["status"], "goed")
        self.assertTrue((documentatie.REPO / uit["video"]).is_file())
        self.assertTrue(uit["scène"])

    def test_video_uitleg_onbekende_taak_blijft_onbekend(self):
        uit = documentatie.video_uitleg("onzin")
        self.assertEqual(uit["status"], "niet vast te stellen")
        self.assertTrue(uit["reden"])


class SneltoetsenTest(unittest.TestCase):
    def test_overzicht_sneltoetsen_komt_uit_de_echte_tabel(self):
        uit = documentatie.overzicht_sneltoetsen()
        self.assertEqual(uit["nummer"], 2964)
        self.assertEqual(uit["status"], "goed")
        self.assertIn("Ctrl+N", uit["tabel"])
        self.assertEqual(uit["aantal"], len(uit["tabel"]))
        self.assertIn("Ctrl+N -> nieuwe-import", uit["bewijs"])


class OefenmodusTest(unittest.TestCase):
    def setUp(self) -> None:
        self.map = Path(tempfile.mkdtemp())

    def test_oefenmodus_bouwt_de_nagemaakte_kaart(self):
        uit = documentatie.oefenmodus(self.map)
        self.assertEqual(uit["nummer"], 2965)
        self.assertEqual(uit["status"], "goed")
        kaart = Path(uit["kaart"])
        self.assertTrue((kaart / "DCIM" / "100MEDIA" / "C0001.MP4").is_file())
        self.assertEqual(uit["aantal"], len(opleiding.OEFENKAART))


class CursusTest(unittest.TestCase):
    def test_cursus_volgt_de_modules_en_de_quickstart(self):
        uit = documentatie.cursus_nieuwe_medewerkers()
        self.assertEqual(uit["nummer"], 2966)
        self.assertEqual(uit["lessen"], opleiding.online_cursus()["aantal_lessen"])
        self.assertEqual(len(uit["modules"]), 5)
        self.assertTrue(any("praktijkstap" in feit for feit in uit["bewijs"]))


class KennisbankTest(unittest.TestCase):
    def test_kennisbank_bundelt_de_bronnen(self):
        uit = documentatie.kennisbank()
        self.assertEqual(uit["nummer"], 2967)
        self.assertEqual(uit["status"], "goed")
        self.assertEqual(uit["aantal"], len(uit["regels"]))
        soorten = {regel["soort"] for regel in uit["regels"]}
        self.assertEqual(soorten, {"vraag", "foutcode", "scherm"})

    def test_kennisbank_zoekt_met_de_bron_erbij(self):
        uit = documentatie.kennisbank(zoek="verified")
        self.assertEqual(uit["status"], "goed")
        self.assertTrue(uit["regels"])
        self.assertTrue(all("bron" in regel for regel in uit["regels"]))

    def test_kennisbank_geen_treffer_blijft_eerlijk(self):
        uit = documentatie.kennisbank(zoek="volstrekt-onvindbaar")
        self.assertEqual(uit["status"], "niet vast te stellen")
        self.assertTrue(uit["reden"])


class VragenbankTest(unittest.TestCase):
    def test_vragenbank_levert_vragen_met_bron(self):
        uit = documentatie.vragenbank()
        self.assertEqual(uit["nummer"], 2968)
        self.assertEqual(uit["aantal"], len(opleiding._faq_regels()))
        self.assertTrue(all(vraag["bron"] for vraag in uit["vragen"]))

    def test_vragenbank_filtert_op_trefwoord(self):
        uit = documentatie.vragenbank(trefwoord="rol")
        self.assertEqual(uit["status"], "goed")
        self.assertTrue(uit["vragen"])


class HandleidingTest(unittest.TestCase):
    def test_handleiding_genereren_volgt_de_schermen(self):
        uit = documentatie.handleiding_genereren()
        self.assertEqual(uit["nummer"], 2969)
        self.assertEqual(len(uit["hoofdstukken"]),
                         len(opleiding.gebruikershandleiding()["hoofdstukken"]))
        self.assertEqual(uit["document"], "")
        self.assertTrue(all(punt["waarde"] == "onbekend" for punt in uit["instellingen"]))
        self.assertTrue(uit["reden"])

    def test_handleiding_neemt_de_meegegeven_instellingen_over(self):
        uit = documentatie.handleiding_genereren({"onedrive_map": "D:/OneDrive"})
        waarden = {punt["punt"]: punt["waarde"] for punt in uit["instellingen"]}
        self.assertEqual(waarden["OneDrive-map"], "D:/OneDrive")
        self.assertNotIn("OneDrive-map", uit["reden"])


class VersieTest(unittest.TestCase):
    def test_documentatie_per_versie_volgt_het_versienummer(self):
        uit = documentatie.documentatie_per_versie()
        self.assertEqual(uit["nummer"], 2970)
        self.assertEqual(uit["status"], "goed")
        self.assertTrue(uit["actueel"])
        self.assertEqual(uit["versie"], documentatie._versie())

    def test_documentatie_per_versie_noemt_geen_ontbrekende_documenten(self):
        """De documenten zijn uit de software gehaald; er wordt naar geen enkel bestand verwezen.

        Wat de module als document opvoert moet er ook echt zijn; is er geen document, dan meldt
        de uitkomst dat met zoveel woorden in plaats van een verdwenen bestand te noemen.
        """
        uit = documentatie.documentatie_per_versie()
        self.assertEqual(documentatie.DOCUMENTEN_PADEN, ())
        for feit in uit["bewijs"]:
            if feit.startswith("document: docs/"):
                pad = feit.split(" ", 1)[1].split(" ")[0]
                self.assertTrue((documentatie.REPO / pad).is_file(), pad)
        self.assertTrue(any("geen" in feit for feit in uit["bewijs"]))

    def test_documentatie_per_versie_onbekend_blijft_onbekend(self):
        uit = documentatie.documentatie_per_versie("9.9.9")
        self.assertEqual(uit["status"], "niet vast te stellen")
        self.assertTrue(uit["reden"])


class StarttipTest(unittest.TestCase):
    def test_starttip_komt_met_een_bron(self):
        uit = documentatie.starttip()
        self.assertEqual(uit["nummer"], 2971)
        self.assertEqual(uit["status"], "goed")
        self.assertTrue(uit["tip"])
        self.assertTrue(uit["bron"])

    def test_starttip_onbekend_onderwerp_blijft_eerlijk(self):
        uit = documentatie.starttip(soort="onzinonderwerp")
        self.assertEqual(uit["status"], "niet vast te stellen")
        self.assertTrue(uit["reden"])


class NieuweFunctiesTest(unittest.TestCase):
    def test_nieuwe_functies_komt_uit_het_changelog(self):
        uit = documentatie.nieuwe_functies(aantal=1)
        self.assertEqual(uit["nummer"], 2972)
        self.assertEqual(uit["status"], "goed")
        self.assertRegex(uit["versie"], r"^\d+\.\d+\.\d+$")
        self.assertEqual(uit["versie"], opleiding.releasenotes(aantal=1)["nieuwste"]["versie"])


class ToetsTest(unittest.TestCase):
    def test_toets_na_opleiding_kijkt_de_antwoorden_na(self):
        juiste = [vraag["juist"] for vraag in documentatie._toetsvragen()]
        uit = documentatie.toets_na_opleiding(juiste)
        self.assertEqual(uit["nummer"], 2973)
        self.assertEqual(uit["status"], "goed")
        self.assertTrue(uit["geslaagd"])
        self.assertEqual(uit["goed"], uit["aantal"])
        self.assertEqual(uit["reden"], "")

    def test_toets_zonder_antwoorden_blijft_open(self):
        uit = documentatie.toets_na_opleiding()
        self.assertEqual(uit["status"], "niet vast te stellen")
        self.assertTrue(uit["reden"])

    def test_toets_met_verkeerd_aantal_antwoorden_weigert(self):
        with self.assertRaises(documentatie.DocumentatieError):
            documentatie.toets_na_opleiding(["2"])


class OefendraaidagTest(unittest.TestCase):
    def setUp(self) -> None:
        self.map = Path(tempfile.mkdtemp())

    def test_oefendraaidag_speelt_de_tegenslagen_na(self):
        uit = documentatie.oefendraaidag(self.map)
        self.assertEqual(uit["nummer"], 2974)
        self.assertEqual(uit["status"], "goed")
        self.assertEqual(len(uit["tegenslagen"]), len(documentatie.OEFENDRAAIDAG))
        self.assertTrue((Path(uit["kaart"]) / "META" / "manifest.xml").is_file())


class NaslagwerkTest(unittest.TestCase):
    def test_naslagwerk_telefoon_is_compact_en_uit_de_echte_opties(self):
        uit = documentatie.naslagwerk_telefoon()
        self.assertEqual(uit["nummer"], 2975)
        self.assertEqual(uit["status"], "goed")
        self.assertEqual(uit["aantal"], len(opleiding.spiekbriefje()["opties"]))
        self.assertIn("--bron", uit["tekst"])


class ScenariohulpTest(unittest.TestCase):
    def test_scenariohulp_geeft_stappen_bij_een_bekende_code(self):
        uit = documentatie.scenariohulp(2)
        self.assertEqual(uit["nummer"], 2976)
        self.assertEqual(uit["status"], "goed")
        self.assertEqual(uit["code"], "2")
        self.assertEqual(len(uit["stappen"]), len(opleiding.STORING_PUNTEN))

    def test_scenariohulp_onbekende_code_blijft_onbekend(self):
        uit = documentatie.scenariohulp("999")
        self.assertEqual(uit["status"], "niet vast te stellen")
        self.assertTrue(uit["reden"])


class NieuwsberichtTest(unittest.TestCase):
    def test_nieuwsbericht_komt_uit_het_changelog(self):
        uit = documentatie.nieuwsbericht()
        self.assertEqual(uit["nummer"], 2977)
        self.assertEqual(uit["status"], "goed")
        self.assertIn(uit["versie"], uit["tekst"])
        self.assertTrue(uit["bewijs"])


class HelpDoorzoekenTest(unittest.TestCase):
    def test_help_doorzoeken_vindt_met_de_bron_erbij(self):
        uit = documentatie.help_doorzoeken("rol")
        self.assertEqual(uit["nummer"], 2978)
        self.assertEqual(uit["status"], "goed")
        self.assertTrue(uit["treffers"])
        self.assertTrue(all(t["bron"] for t in uit["treffers"]))

    def test_help_doorzoeken_geen_treffer_blijft_eerlijk(self):
        uit = documentatie.help_doorzoeken("volstrekt-onvindbaar")
        self.assertEqual(uit["status"], "niet vast te stellen")
        self.assertTrue(uit["reden"])

    def test_help_doorzoeken_zonder_zoekwoord_weigert(self):
        with self.assertRaises(documentatie.DocumentatieError):
            documentatie.help_doorzoeken("")


class FoutmeldingKortTest(unittest.TestCase):
    def test_foutmelding_kort_herkent_een_foutcode(self):
        uit = documentatie.foutmelding_kort(2)
        self.assertEqual(uit["nummer"], 2979)
        self.assertEqual(uit["status"], "goed")
        self.assertTrue(uit["advies"])
        self.assertEqual(uit["code"], "2")

    def test_foutmelding_kort_zet_een_technische_fout_om(self):
        uit = documentatie.foutmelding_kort(FileNotFoundError("weg"))
        self.assertEqual(uit["status"], "goed")
        self.assertTrue(uit["kort"])
        self.assertTrue(uit["advies"])


class OpleidingsvoortgangTest(unittest.TestCase):
    def test_opleidingsvoortgang_houdt_bij_wat_openstaat(self):
        onderdelen = documentatie.opleidingsvoortgang()["onderdelen"]
        gedaan = onderdelen[:2]
        uit = documentatie.opleidingsvoortgang(gedaan)
        self.assertEqual(uit["nummer"], 2980)
        self.assertEqual(uit["gedaan"], gedaan)
        self.assertEqual(len(uit["open"]), len(onderdelen) - 2)
        self.assertFalse(uit["klaar"])
        self.assertTrue(uit["reden"])

    def test_opleidingsvoortgang_is_klaar_als_alles_gedaan_is(self):
        onderdelen = documentatie.opleidingsvoortgang()["onderdelen"]
        uit = documentatie.opleidingsvoortgang(onderdelen)
        self.assertTrue(uit["klaar"])
        self.assertEqual(uit["open"], [])
        self.assertEqual(uit["reden"], "")
        self.assertEqual(uit["voortgang"], 100)

    def test_een_onbekend_onderdeel_wordt_geweigerd(self):
        with self.assertRaises(documentatie.DocumentatieError):
            documentatie.opleidingsvoortgang(["dit onderdeel bestaat niet"])


class BeschrijfTest(unittest.TestCase):
    def test_beschrijf_noemt_alle_twintig_opties(self):
        tekst = documentatie.beschrijf()
        self.assertIn("2961", tekst)
        self.assertIn("2980", tekst)
        for nummer, titel, functie in documentatie.OPTIES:
            self.assertIn(titel, tekst)
            self.assertIn(functie, tekst)


if __name__ == "__main__":
    unittest.main()
