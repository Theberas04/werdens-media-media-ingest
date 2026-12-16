"""Tests voor de groepen F, G en H van het 50-boek (opties 38-50)."""
from __future__ import annotations

import json
import tempfile
import unittest
import zipfile
from datetime import date
from pathlib import Path

from werkspoor import vijftig_media
class ProxykeuzeTest(unittest.TestCase):
    def test_bekende_productie_krijgt_de_vaste_codec(self) -> None:
        uit = vijftig_media.proxykeuze("Omroep Noord")
        self.assertTrue(uit["bekend"])
        self.assertEqual(uit["specificatie"]["sleutel"], "h264")

    def test_onbekende_productie_valt_terug_op_de_standaard(self) -> None:
        uit = vijftig_media.proxykeuze("Onbekend Bedrijf")
        self.assertFalse(uit["bekend"])
        self.assertEqual(uit["specificatie"]["sleutel"], "dnxhr")
        self.assertIn("Geen vaste keuze", uit["tekst"])

    def test_eigen_keuzetabel_wordt_gebruikt(self) -> None:
        uit = vijftig_media.proxykeuze("Klant X", keuzes={"Klant X": {"codec": "dnxhr_hq"}})
        self.assertTrue(uit["bekend"])
        self.assertEqual(uit["specificatie"]["sleutel"], "dnxhr_hq")


class ContactsheetTest(unittest.TestCase):
    def setUp(self) -> None:
        self.map = Path(tempfile.mkdtemp())

    def test_plant_een_tegel_per_clip(self) -> None:
        uit = vijftig_media.contactsheet_per_kaart(
            "K01", [{"naam": "A001.mov", "duur": 10.0}, {"naam": "A002.mov", "duur": 20.0}],
            kolommen=5)
        self.assertEqual(uit["aantal_tegels"], 2)
        self.assertEqual(uit["rijen"], 1)
        self.assertEqual(uit["tegels"][0]["kolom"], 0)
        self.assertEqual(uit["tegels"][1]["kolom"], 1)
        self.assertTrue(uit["tegels"][0]["tijdstip"])

    def test_onbekende_duur_verzint_geen_tijdstip(self) -> None:
        uit = vijftig_media.contactsheet_per_kaart("K01", [{"naam": "A001.mov"}])
        self.assertTrue(uit["tegels"][0]["duur_onbekend"])
        self.assertEqual(uit["tegels"][0]["tijdstip"], "")

    def test_meerdere_tegels_per_clip(self) -> None:
        uit = vijftig_media.contactsheet_per_kaart(
            "K01", [{"naam": "A001.mov", "duur": 60.0}], aantal_per_clip=4)
        self.assertEqual(uit["aantal_tegels"], 4)
        self.assertNotEqual(uit["tegels"][0]["tijdstip"], uit["tegels"][3]["tijdstip"])

    def test_plan_wordt_weggeschreven(self) -> None:
        uit = vijftig_media.contactsheet_per_kaart(
            "K01", [{"naam": "A001.mov", "duur": 5.0}], werkmap=self.map)
        self.assertTrue(Path(uit["geschreven"]).is_file())

    def test_weigert_een_werkmap_die_niet_bestaat(self) -> None:
        with self.assertRaises(NotADirectoryError):
            vijftig_media.contactsheet_per_kaart("K01", [], werkmap=self.map / "nee")


class GeluidscontroleTest(unittest.TestCase):
    def setUp(self) -> None:
        self.map = Path(tempfile.mkdtemp())

    def test_expliciet_zonder_geluid_wordt_gemeld(self) -> None:
        uit = vijftig_media.geluidscontrole([
            {"naam": "a.mov", "heeft_audio": False}, {"naam": "b.mov", "heeft_audio": True}])
        self.assertEqual(uit["zonder_audio"], ["a.mov"])

    def test_audiosporen_tellen(self) -> None:
        uit = vijftig_media.geluidscontrole([{"naam": "a.mov", "audiosporen": 0}])
        self.assertIn("a.mov", uit["zonder_audio"])

    def test_aanwijzing_in_de_kop_wordt_gevonden(self) -> None:
        bestand = self.map / "met.mov"
        bestand.write_bytes(b"ftyp" + b"mp4a" + b"\x00" * 100)
        uit = vijftig_media.geluidscontrole([{"pad": str(bestand)}])
        self.assertIn("aanwezig", uit["regels"][0]["geluid"])

    def test_zonder_aanwijzing_is_onbekend_niet_ontbrekend(self) -> None:
        bestand = self.map / "zonder.mov"
        bestand.write_bytes(b"ftyp" + b"avc1" + b"\x00" * 100)
        uit = vijftig_media.geluidscontrole([{"pad": str(bestand)}])
        self.assertEqual(uit["regels"][0]["geluid"], "onbekend")
        self.assertIn("zonder.mov", uit["onbekend"])


class MetadatacontroleTest(unittest.TestCase):
    def test_afwijking_met_de_ingest_wordt_gemeld(self) -> None:
        uit = vijftig_media.metadatacontrole(
            [{"naam": "C001.mov", "tijdcode": "01:00:00:00", "cameranaam": "A"}],
            ingest=[{"clipnummer": "C001", "tijdcode": "02:00:00:00", "cameranaam": "A"}])
        self.assertEqual(uit["afwijkingen"][0]["velden"], ["tijdcode"])

    def test_clipnummer_wordt_uit_de_bestandsnaam_gehaald(self) -> None:
        uit = vijftig_media.metadatacontrole([{"naam": "C012.mov", "tijdcode": "x"}])
        self.assertEqual(uit["regels"][0]["clipnummer"], "C012")
        self.assertIn("cameranaam", uit["ontbrekend"][0]["velden"])

    def test_clip_zonder_ingest_regel_wordt_gemeld(self) -> None:
        uit = vijftig_media.metadatacontrole(
            [{"naam": "C001.mov", "tijdcode": "01", "cameranaam": "A"}], ingest=[])
        self.assertEqual(uit["zonder_ingest"], ["C001.mov"])


class ReviewuploadTest(unittest.TestCase):
    def setUp(self) -> None:
        self.map = Path(tempfile.mkdtemp())

    def test_alleen_proxies_in_de_wachtrij(self) -> None:
        uit = vijftig_media.reviewupload(["A001.mov", "A002.mxf"], self.map,
                                         dienst="frame.io", klant="Klant")
        self.assertEqual(uit["aantal"], 2)
        self.assertTrue(all(t["proxy"].endswith(".mp4") for t in uit["taken"]))
        self.assertTrue(all(t["originel"].endswith((".mov", ".mxf")) for t in uit["taken"]))
        self.assertTrue(Path(uit["geschreven"]).is_file())
        self.assertFalse(uit["uitgevoerd"])

    def test_weigert_een_doelmap_die_niet_bestaat(self) -> None:
        with self.assertRaises(NotADirectoryError):
            vijftig_media.reviewupload(["A001.mov"], self.map / "nee")


class HernoemenTest(unittest.TestCase):
    def setUp(self) -> None:
        self.bron = Path(tempfile.mkdtemp())
        self.doel = Path(tempfile.mkdtemp())

    def _maak(self) -> None:
        (self.bron / "A001.mov").write_bytes(b"x")
        (self.bron / "A002.mov").write_bytes(b"y")

    def test_schema_bouwt_en_toetst_een_naam(self) -> None:
        naam = vijftig_media.hernoemschema(
            "{kaart}_{clipnummer:03d}", {"kaart": "K01", "clipnummer": 7}, extensie=".mov")
        self.assertEqual(naam, "K01_007.mov")

    def test_schema_weigert_onbekende_velden(self) -> None:
        with self.assertRaises(ValueError):
            vijftig_media.hernoemschema("{onzin}", {"naam": "a"})

    def test_schema_weigert_onbruikbare_tekens(self) -> None:
        with self.assertRaises(ValueError):
            vijftig_media.hernoemschema("{kaart}/x", {"kaart": "K1"})

    def test_hernoemen_schrijft_opdrachten_maar_raakt_niets_aan(self) -> None:
        self._maak()
        uit = vijftig_media.automatisch_hernoemen(
            self.bron, self.doel, sjabloon="{kaart}_{clipnummer:03d}", kaart="K01")
        self.assertEqual(uit["aantal"], 2)
        self.assertEqual(uit["uitgevoerd"], 0)
        self.assertTrue((self.bron / "A001.mov").is_file())
        self.assertTrue(Path(uit["opdrachten"]).is_file())
        self.assertTrue(Path(uit["script"]).is_file())

    def test_hernoemen_kan_echt_uitvoeren(self) -> None:
        self._maak()
        uit = vijftig_media.automatisch_hernoemen(
            self.bron, self.doel, sjabloon="{kaart}_{clipnummer:03d}", kaart="K01",
            uitvoeren=True)
        self.assertEqual(uit["uitgevoerd"], 2)
        self.assertTrue((self.bron / "K01_001.mov").is_file())
        self.assertFalse((self.bron / "A001.mov").is_file())

    def test_twee_dezelfde_namen_wordt_geweigerd(self) -> None:
        self._maak()
        with self.assertRaises(ValueError):
            vijftig_media.automatisch_hernoemen(self.bron, self.doel, sjabloon="clip")


class WerkbonTest(unittest.TestCase):
    def setUp(self) -> None:
        self.map = Path(tempfile.mkdtemp())

    def test_noteer_weigert_een_leeg_veld(self) -> None:
        bon = vijftig_media.Werkbon()
        with self.assertRaises(ValueError):
            bon.noteer(kaart="K01", camera="", scène="1A", wie="Tom")

    def test_bundelt_per_kaart(self) -> None:
        bon = vijftig_media.Werkbon()
        bon.noteer(kaart="K01", camera="A", scène="1A", wie="Tom")
        bon.noteer(kaart="K01", camera="B", scène="2B", wie="Sanne")
        bundel = bon.per_kaart()
        self.assertEqual(bundel["K01"]["wie"], ["Tom", "Sanne"])
        self.assertEqual(len(bundel["K01"]["camera's"]), 2)

    def test_schrijft_een_leesbare_bon(self) -> None:
        bon = vijftig_media.Werkbon()
        bon.noteer(kaart="K01", camera="A", scène="1A", wie="Tom")
        pad = bon.schrijf(self.map / "bon.txt")
        inhoud = pad.read_text(encoding="utf-8")
        self.assertIn("Werkbon per kaart", inhoud)
        self.assertIn("K01", inhoud)


class DraaidagTest(unittest.TestCase):
    def _planning(self) -> list[dict]:
        return [{"datum": "2026-12-16", "productie": "P", "kaarten": ["K1", "K2"],
                 "operator": "Tom", "klant": "Klant", "bestemming": ""}]

    def test_afvinklijst_uit_de_planning(self) -> None:
        plan = vijftig_media.draaidag_afvinklijst(self._planning(), "2026-12-16")
        self.assertEqual(plan["aantal"], 2)
        self.assertEqual([k["kaart"] for k in plan["verwacht"]], ["K1", "K2"])

    def test_afvinken_meldt_de_voortgang(self) -> None:
        plan = vijftig_media.draaidag_afvinklijst(self._planning(), date(2026, 12, 16))
        uit = vijftig_media.vink_af(plan, "K1")
        self.assertTrue(uit["gevonden"])
        self.assertEqual(uit["binnen"], ["K1"])
        mis = vijftig_media.vink_af(plan, "K9")
        self.assertFalse(mis["gevonden"])


class TerugkoppelingTest(unittest.TestCase):
    def test_telt_alleen_veilige_kaarten(self) -> None:
        uit = vijftig_media.terugkoppeling_naar_set(
            [{"kaart": "K1", "status": "veilig"}, {"kaart": "K2", "status": "binnen"}],
            productie="P")
        self.assertEqual(uit["veilig"], 1)
        self.assertEqual(uit["totaal"], 2)
        self.assertFalse(uit["klaar"])
        self.assertIn("bericht", uit)


class SjabloonTest(unittest.TestCase):
    def setUp(self) -> None:
        self.map = Path(tempfile.mkdtemp())

    def test_zet_en_vraagt_op(self) -> None:
        boek = vijftig_media.Sjabloonboek()
        boek.zet("Klant X", {"voorvoegsel": "KX", "bestemming": "/mnt/ssd"})
        uit = boek.voor("Klant X")
        self.assertTrue(uit["bekend"])
        self.assertEqual(uit["sjabloon"]["voorvoegsel"], "KX")

    def test_onbekende_klant_valt_terug_op_de_standaard(self) -> None:
        uit = vijftig_media.Sjabloonboek().voor("Nieuw")
        self.assertFalse(uit["bekend"])
        self.assertIn("naamsjabloon", uit["sjabloon"])

    def test_bewaar_en_laad(self) -> None:
        boek = vijftig_media.Sjabloonboek()
        boek.zet("Klant X", {"voorvoegsel": "KX"})
        pad = boek.bewaar(self.map / "sjablonen.json")
        terug = vijftig_media.Sjabloonboek.laad(pad)
        self.assertTrue(terug.voor("Klant X")["bekend"])


class BijwerkenTest(unittest.TestCase):
    def test_kiest_de_nieuwste_versie_van_het_kanaal(self) -> None:
        kanaal = {"stabiel": ["1.0.0", "1.2.0"], "test": ["1.3.0-beta"]}
        uit = vijftig_media.automatisch_bijwerken("1.1.0", kanaal, kanaal="stabiel")
        self.assertEqual(uit["gekozen"], "1.2.0")
        self.assertTrue(uit["uitvoeren"])
        self.assertTrue(uit["plan"]["terugrol_mogelijk"])

    def test_onbekend_kanaal_doet_niets(self) -> None:
        uit = vijftig_media.automatisch_bijwerken("1.0.0", {"stabiel": ["1.1.0"]},
                                                  kanaal="alfa")
        self.assertIsNone(uit["gekozen"])
        self.assertFalse(uit["uitvoeren"])

    def test_bij_een_gelijk_blijvende_versie_gebeurt_er_niets(self) -> None:
        uit = vijftig_media.automatisch_bijwerken("1.2.0", {"stabiel": ["1.2.0"]})
        self.assertEqual(uit["gekozen"], "1.2.0")
        self.assertFalse(uit["uitvoeren"])


class InstellingenTest(unittest.TestCase):
    def setUp(self) -> None:
        self.map = Path(tempfile.mkdtemp())

    def test_exporteer_en_lees_terug(self) -> None:
        uit = vijftig_media.instellingen_exporteren(
            {"taal": "nl"}, self.map / "instellingen.json",
            gebruikers=[{"naam": "Tom"}], rechten={"Tom": "beheerder"})
        self.assertTrue(Path(uit["pad"]).is_file())
        terug = vijftig_media.instellingen_inlezen(
            uit["pad"], verwachte_sha256=uit["sha256"])
        self.assertTrue(terug["geladen"])
        self.assertEqual(terug["instellingen"]["taal"], "nl")
        self.assertEqual(len(terug["gebruikers"]), 1)

    def test_verkeerde_controlesom_weigert_terugzetten(self) -> None:
        uit = vijftig_media.instellingen_exporteren({"taal": "nl"}, self.map / "i.json")
        terug = vijftig_media.instellingen_inlezen(uit["pad"], verwachte_sha256="0" * 64)
        self.assertFalse(terug["geladen"])

    def test_ontbrekend_bestand_wordt_gemeld(self) -> None:
        with self.assertRaises(FileNotFoundError):
            vijftig_media.instellingen_inlezen(self.map / "nee.json")


class DiagnosebundelTest(unittest.TestCase):
    def setUp(self) -> None:
        self.map = Path(tempfile.mkdtemp())

    def test_bundelt_logboeken_en_versie_in_een_zip(self) -> None:
        log = self.map / "app.log"
        log.write_text("regel 1\nregel 2\n", encoding="utf-8")
        doel = self.map / "diagnose.zip"
        uit = vijftig_media.diagnosebundel(
            [log], doel_pad=doel, versie="1.2.3",
            schijfstatus={"SSD-A": "in orde"}, extra_status={"melding": "geen"})
        self.assertTrue(doel.is_file())
        self.assertEqual(uit["versie"], "1.2.3")
        with zipfile.ZipFile(doel) as archief:
            namen = archief.namelist()
            self.assertIn("app.log", namen)
            self.assertIn("status.json", namen)
            status = json.loads(archief.read("status.json"))
        self.assertEqual(status["versie"], "1.2.3")
        self.assertEqual(status["schijfstatus"], {"SSD-A": "in orde"})


class BeschrijfTest(unittest.TestCase):
    def test_beschrijf_noemt_alle_dertien_opties(self) -> None:
        tekst = vijftig_media.beschrijf()
        self.assertEqual(len(vijftig_media.OPTIES), 13)
        for nummer, titel, functie in vijftig_media.OPTIES:
            self.assertIn(titel, tekst)
            self.assertIn(functie, tekst)

    def test_tabel_geeft_een_rij_per_optie(self) -> None:
        rijen = vijftig_media.tabel()
        self.assertEqual(rijen[0]["nummer"], 38)
        self.assertEqual(rijen[-1]["nummer"], 50)


if __name__ == "__main__":
    unittest.main()
