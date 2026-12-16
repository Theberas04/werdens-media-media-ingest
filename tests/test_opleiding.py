"""Tests voor groep T (500-boek 381-400): opleiding en documentatie."""
from __future__ import annotations

import hashlib
import tempfile
import unittest
from pathlib import Path

from applicatie import accounts
from naslag import opleiding
class HandleidingTest(unittest.TestCase):
    def test_gebruikershandleiding_volgt_de_echte_schermen(self) -> None:
        uit = opleiding.gebruikershandleiding()
        self.assertEqual(uit["aantal"], len(accounts.WERKRUIMTE_LABELS))
        self.assertIn("Gebruikershandleiding", uit["tekst"])
        self.assertTrue(all("titel" in hoofdstuk for hoofdstuk in uit["hoofdstukken"]))

    def test_quickstart_telt_zeven_stappen(self) -> None:
        uit = opleiding.quickstart()
        self.assertEqual(uit["aantal"], 7)
        self.assertEqual([stap["stap"] for stap in uit["stappen"]], list(range(1, 8)))
        self.assertTrue(any("--doel" in stap["gereedschap"] for stap in uit["stappen"]))

    def test_video_instructie_rekent_de_duur_uit(self) -> None:
        uit = opleiding.video_instructie()
        self.assertEqual(uit["totaal_seconden"], 150)
        self.assertEqual(uit["duur"], "2 min 30 sec")
        self.assertEqual(len(uit["scènes"]), 6)

    def test_de_drie_handleidingen_hebben_stappen(self) -> None:
        for functie in (opleiding.onderhoudshandleiding, opleiding.installatiehandleiding,
                        opleiding.netwerkhandleiding):
            uit = functie()
            self.assertGreaterEqual(uit["aantal"], 6)
            self.assertEqual([stap["stap"] for stap in uit["stappen"]],
                             list(range(1, uit["aantal"] + 1)))
            self.assertIn(uit["titel"], uit["tekst"])


class BriefjeTest(unittest.TestCase):
    def test_spiekbriefje_komt_uit_de_echte_opties(self) -> None:
        uit = opleiding.spiekbriefje()
        self.assertGreater(uit["aantal"], 20)
        vlaggen = [optie["vlag"] for optie in uit["opties"]]
        self.assertIn("--bron", vlaggen)
        self.assertIn("--doel", vlaggen)
        self.assertIn("--controleer", vlaggen)

    def test_spiekbriefje_filtert_op_een_stuk_naam(self) -> None:
        uit = opleiding.spiekbriefje(alleen="schijf")
        self.assertGreater(uit["aantal"], 0)
        self.assertTrue(all("schijf" in optie["vlag"] for optie in uit["opties"]))
        self.assertIn("--schijfcontrole", [optie["vlag"] for optie in uit["opties"]])


class StickerTest(unittest.TestCase):
    def test_sticker_blijft_binnen_de_breedte(self) -> None:
        uit = opleiding.stickertekst(
            "De kaarten pas leegmaken nadat beide kopieen gecontroleerd zijn.",
            breedte=16, kop="LET OP")
        self.assertTrue(uit["past"])
        self.assertTrue(all(len(regel) <= 16 for regel in uit["regels"]))
        self.assertLessEqual(uit["langste"], 16)

    def test_sticker_breekt_een_te_lang_woord_hard_af(self) -> None:
        uit = opleiding.stickertekst("abcdefghijklmnopqrstuvwxyz", breedte=10)
        self.assertTrue(uit["past"])
        self.assertTrue(all(len(regel) <= 10 for regel in uit["regels"]))

    def test_sticker_weigert_een_onmogelijke_breedte(self) -> None:
        with self.assertRaises(opleiding.OpleidingError):
            opleiding.stickertekst("iets", breedte=0)


class LesTest(unittest.TestCase):
    def test_training_op_locatie_rekent_de_tijden_uit(self) -> None:
        uit = opleiding.training_op_locatie(start="09:00")
        self.assertEqual(uit["totaal_minuten"], 240)
        self.assertEqual(uit["duur"], "4 uur 0 min")
        self.assertEqual(uit["programma"][0]["van"], "09:00")
        self.assertEqual(uit["programma"][-1]["tot"], "13:00")

    def test_online_cursus_telt_lessen_en_uren(self) -> None:
        uit = opleiding.online_cursus()
        self.assertEqual(uit["aantal_lessen"], 15)
        self.assertEqual(uit["totaal_minuten"], 201)
        self.assertEqual(sum(module["lessen"] for module in uit["modules"]), 15)


class MateriaalTest(unittest.TestCase):
    def setUp(self) -> None:
        self.map = Path(tempfile.mkdtemp())

    def test_oefenomgeving_bouwt_een_nagemaakte_kaart(self) -> None:
        uit = opleiding.oefenomgeving(self.map)
        self.assertEqual(uit["aantal"], len(opleiding.OEFENKAART))
        kaart = Path(uit["kaart"])
        self.assertTrue((kaart / "DCIM" / "100MEDIA" / "C0001.MP4").is_file())
        self.assertIn("META/manifest.xml", uit["bestanden"])

    def test_oefenomgeving_overschrijft_niets(self) -> None:
        eerste = opleiding.oefenomgeving(self.map)
        tweede = opleiding.oefenomgeving(self.map)
        self.assertEqual(tweede["aantal"], 0)
        self.assertEqual(eerste["kaart"], tweede["kaart"])
        self.assertTrue((Path(tweede["kaart"]) / "META" / "readme.txt").is_file())

    def test_oefenomgeving_weigert_een_map_die_niet_bestaat(self) -> None:
        with self.assertRaises(opleiding.OpleidingError):
            opleiding.oefenomgeving(self.map / "bestaat-niet")

    def test_testset_schrijft_bestanden_met_een_bekende_controlesom(self) -> None:
        uit = opleiding.testset(self.map)
        self.assertEqual(uit["aantal"], len(opleiding.TESTSET))
        for bestand in uit["bestanden"]:
            inhoud = (Path(uit["map"]) / bestand["naam"]).read_bytes()
            self.assertEqual(len(inhoud), bestand["bytes"])
            self.assertEqual(hashlib.sha256(inhoud).hexdigest(), bestand["sha256"])

    def test_testset_weigert_een_map_die_niet_bestaat(self) -> None:
        with self.assertRaises(opleiding.OpleidingError):
            opleiding.testset(self.map / "bestaat-niet")


class OpzoekTest(unittest.TestCase):
    def test_zoekantwoord_vindt_een_trefwoord_met_bron(self) -> None:
        uit = opleiding.zoekantwoord("verified")
        self.assertTrue(uit["gevonden"])
        self.assertTrue(uit["bron"])
        uit2 = opleiding.zoekantwoord("rechten")
        self.assertTrue(uit2["gevonden"])
        self.assertIn("beheerder", uit2["antwoord"])

    def test_zoekantwoord_verzint_niets_bij_geen_treffer(self) -> None:
        uit = opleiding.zoekantwoord("onzinwoordinhetniets")
        self.assertFalse(uit["gevonden"])
        self.assertIn("Probeer", uit["tekst"])

    def test_foutcode_geeft_uitleg_en_actie(self) -> None:
        twee = opleiding.foutcode(2)
        self.assertTrue(twee["gevonden"])
        self.assertEqual(twee["titel"], "Fout")
        self.assertTrue(twee["te_doen"])
        self.assertTrue(twee["bron"])
        nul = opleiding.foutcode("0")
        self.assertEqual(nul["titel"], "In orde")

    def test_foutcode_herkent_een_foutnaam(self) -> None:
        self.assertEqual(opleiding.foutcode("AuthError")["titel"], "Aanmelding geweigerd")

    def test_foutcode_onbekend_blijft_onbekend(self) -> None:
        uit = opleiding.foutcode("999")
        self.assertFalse(uit["gevonden"])
        self.assertIn("Onbekende foutcode", uit["tekst"])


class ChecklistTest(unittest.TestCase):
    def test_draaidag_checklist_houdt_bij_wat_openstaat(self) -> None:
        lijst = opleiding.draaidag_checklist()
        eerste = lijst.punten[0]
        self.assertEqual(len(lijst.open_punten()), len(lijst.punten))
        lijst.vink_af(eerste)
        self.assertNotIn(eerste, lijst.open_punten())
        self.assertEqual(lijst.stand()["afgevinkt"], 1)
        lijst.vink_uit(eerste)
        self.assertIn(eerste, lijst.open_punten())

    def test_een_onbekend_punt_wordt_geweigerd(self) -> None:
        lijst = opleiding.draaidag_checklist()
        with self.assertRaises(opleiding.OpleidingError):
            lijst.vink_af("dit punt bestaat niet")

    def test_een_volledig_afgevinkte_lijst_is_klaar(self) -> None:
        lijst = opleiding.storing_checklist()
        for punt in opleiding.STORING_PUNTEN:
            lijst.vink_af(punt)
        self.assertTrue(lijst.klaar())
        self.assertEqual(lijst.stand()["open"], [])
        self.assertIn("[x]", lijst.beschrijf())


class RollenTest(unittest.TestCase):
    def test_rollen_uitleg_volgt_de_rechten_van_het_dashboard(self) -> None:
        uit = opleiding.rollen_uitleg()
        self.assertEqual(uit["aantal"], 4)
        per_sleutel = {rol["sleutel"]: rol for rol in uit["rollen"]}
        self.assertEqual(per_sleutel["beheerder"]["aantal_rechten"],
                         len(accounts.ROLES["beheerder"]["capabilities"]))
        self.assertEqual(per_sleutel["kijker"]["mag"], ["documenten lezen"])
        self.assertIn("kaarten innemen", per_sleutel["operator"]["mag"])

    def test_overdrachtsdocument_heeft_de_vaste_punten(self) -> None:
        leeg = opleiding.overdrachtsdocument()
        self.assertEqual(leeg["aantal"], 8)
        self.assertTrue(all(punt["waarde"] == "onbekend" for punt in leeg["punten"]))
        vol = opleiding.overdrachtsdocument({"opdrachtgever": "Van Dijk", "kaart": "CAM-A-001"})
        waarden = {punt["punt"]: punt["waarde"] for punt in vol["punten"]}
        self.assertEqual(waarden["Opdrachtgever"], "Van Dijk")
        self.assertEqual(waarden["Kaart"], "CAM-A-001")


class ReleaseTest(unittest.TestCase):
    def test_releasenotes_komen_uit_het_changelog(self) -> None:
        uit = opleiding.releasenotes(aantal=3)
        self.assertEqual(uit["aantal"], 3)
        self.assertRegex(uit["nieuwste"]["versie"], r"^\d+\.\d+\.\d+$")
        self.assertTrue(uit["nieuwste"]["punten"])

    def test_releasenotes_weigert_nul_versies(self) -> None:
        with self.assertRaises(opleiding.OpleidingError):
            opleiding.releasenotes(aantal=0)


class DemonstratieTest(unittest.TestCase):
    def test_demonstratie_telt_de_tijd(self) -> None:
        uit = opleiding.demonstratie()
        self.assertEqual(uit["totaal_minuten"], 35)
        self.assertEqual(uit["duur"], "35 min")


class BeschrijfTest(unittest.TestCase):
    def test_beschrijf_noemt_alle_twintig_opties(self) -> None:
        tekst = opleiding.beschrijf()
        self.assertIn("381", tekst)
        self.assertIn("400", tekst)
        for nummer, titel, functie in opleiding.OPTIES:
            self.assertIn(titel, tekst)
            self.assertIn(functie, tekst)
        self.assertIn("Gebruikershandleiding", tekst)


if __name__ == "__main__":
    unittest.main()
