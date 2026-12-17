"""Tests voor groep DA (3000-boek 2041-2060): foutherstel en herkansing.

Elke optie wordt tegen een echte tijdelijke map en echte bestanden getoetst: eerst
het goede geval (het bestand is er en leest), daarna het ontbrekende of foutieve
geval (het bestand is er niet, is beschadigd, of het journaal ontbreekt). Zo komt
naar voren of de functie iets verzint of eerlijk blijft.

De controlesommen waarmee vergeleken wordt, komen uit ``inname.verificatie``
(dezelfde bron die de functies zelf gebruiken), zodat een functie die een vaste
waarde zou teruggeven niet door deze tests komt.
"""
from __future__ import annotations

import hashlib
import json
import tempfile
import unittest
from pathlib import Path

from inname import foutherstel


def _sha256(pad: Path) -> str:
    """Een onafhankelijk nagerekende SHA-256, los van de module."""
    digest = hashlib.sha256()
    with pad.open("rb") as stroom:
        for blok in iter(lambda: stroom.read(65536), b""):
            digest.update(blok)
    return digest.hexdigest()


class FoutherstelTest(unittest.TestCase):
    def setUp(self) -> None:
        self.map = Path(tempfile.mkdtemp())
        self.bestand = self.map / "A001.MOV"
        self.bestand.write_bytes(b"beeldmateriaal-nep")  # klein maar echt leesbaar

    # -- 2041 automatisch opnieuw proberen ---------------------------------

    def test_2041_leest_een_goed_bestand_in_een_poging(self):
        uit = foutherstel.automatisch_opnieuw_proberen(self.bestand, max_pogingen=3)
        self.assertEqual(uit["status"], "gelezen")
        self.assertEqual(uit["poging"], 1)
        self.assertEqual(uit["digest"], _sha256(self.bestand))
        self.assertEqual(len(uit["bewijs"]), 1)

    def test_2041_meldt_een_bestand_dat_blijft_mislukken(self):
        uit = foutherstel.automatisch_opnieuw_proberen(self.map / "weg.MOV", max_pogingen=2)
        self.assertEqual(uit["status"], "mislukt")
        self.assertEqual(len(uit["pogingen"]), 2)
        self.assertTrue(all(not p["gelukt"] for p in uit["pogingen"]))
        self.assertIn("onleesbaar", uit["reden"])

    def test_2041_weigert_een_onzinnig_aantal_pogingen(self):
        with self.assertRaises(foutherstel.FoutherstelError):
            foutherstel.automatisch_opnieuw_proberen(self.bestand, max_pogingen=0)

    # -- 2042 herkansing bij leesfout --------------------------------------

    def test_2042_zet_een_onleesbaar_bestand_in_de_wachtrij(self):
        wachtrij = self.map / "wachtrij.jsonl"
        uit = foutherstel.herkansing_bij_leesfout(self.map / "weg.MOV", wachtrij_pad=wachtrij)
        self.assertEqual(uit["status"], "in_wachtrij")
        self.assertTrue(wachtrij.is_file())
        self.assertEqual(len(foutherstel._lees_regels(wachtrij)), 1)

    def test_2042_zet_een_leesbaar_bestand_niet_in_de_wachtrij(self):
        wachtrij = self.map / "wachtrij.jsonl"
        uit = foutherstel.herkansing_bij_leesfout(self.bestand, wachtrij_pad=wachtrij)
        self.assertEqual(uit["status"], "niet_nodig")
        self.assertFalse(wachtrij.is_file())

    # -- 2043 wachtrij mislukte bestanden ----------------------------------

    def test_2043_toont_de_wachtrij(self):
        wachtrij = self.map / "wachtrij.jsonl"
        wachtrij.write_text(
            '{"bestand": "A.MOV", "fout": "IO", "moment": "2026-12-17T10:00:00+00:00"}\n'
            '{"bestand": "B.MOV", "fout": "IO", "moment": "2026-12-17T10:01:00+00:00"}\n',
            encoding="utf-8")
        uit = foutherstel.wachtrij_mislukte_bestanden(wachtrij)
        self.assertEqual(uit["status"], "gevuld")
        self.assertEqual(uit["aantal"], 2)
        self.assertEqual(uit["bestanden"], ["A.MOV", "B.MOV"])

    def test_2043_zonder_wachtrijbestand_is_de_wachtrij_leeg(self):
        uit = foutherstel.wachtrij_mislukte_bestanden(self.map / "geen.jsonl")
        self.assertEqual(uit["status"], "leeg")
        self.assertEqual(uit["aantal"], 0)
        self.assertIn("Geen mislukte", uit["reden"])

    # -- 2044 handmatige herkansing ----------------------------------------

    def test_2044_herkanst_en_laat_alleen_openstaande_bestanden_staan(self):
        wachtrij = self.map / "wachtrij.jsonl"
        # Met json.dumps en niet met een f-string: een Windows-pad bevat backslashes en die zijn in
        # een met de hand geschreven JSON-regel een stuurteken. Dan las de functie op de host wel en
        # in de pijplijn niet, en dat kostte een hele bouw.
        wachtrij.write_text(
            json.dumps({"bestand": str(self.bestand), "fout": "IO"}) + "\n"
            + json.dumps({"bestand": str(self.map / "weg.MOV"), "fout": "IO"}) + "\n",
            encoding="utf-8")
        log = self.map / "log.jsonl"
        uit = foutherstel.handmatige_herkansing(wachtrij, logboek_pad=log)
        self.assertEqual(uit["status"], "klaar")
        self.assertEqual([b for b in uit["gelukt"]], [str(self.bestand)])
        self.assertEqual(len(uit["mislukt"]), 1)
        self.assertTrue(log.is_file())
        rest = foutherstel._lees_regels(wachtrij)
        self.assertEqual(len(rest), 1)

    def test_2044_een_onleesbare_regel_verdwijnt_niet_en_wordt_gemeld(self):
        """Een half geschreven regel mag geen stil verlies zijn, en de wachtrij heet dan niet leeg."""
        wachtrij = self.map / "wachtrij.jsonl"
        wachtrij.write_text(
            json.dumps({"bestand": str(self.bestand), "fout": "IO"}) + "\n" + '{"bestand": "half\n',
            encoding="utf-8")
        uit = foutherstel.handmatige_herkansing(wachtrij)
        self.assertEqual(uit["status"], "klaar")
        self.assertEqual(uit["ongelezen"], 1)
        self.assertIn("bleven ongelezen staan", uit["reden"])
        self.assertIn('{"bestand": "half', wachtrij.read_text(encoding="utf-8"))

    def test_2044_een_onleesbare_wachtrij_heet_niet_leeg(self):
        wachtrij = self.map / "wachtrij.jsonl"
        ruw = '{"bestand": "half\n'
        wachtrij.write_text(ruw, encoding="utf-8")
        uit = foutherstel.handmatige_herkansing(wachtrij)
        self.assertEqual(uit["status"], "onleesbaar")
        self.assertNotIn("leeg", uit["status"])
        self.assertIn("niet te lezen", uit["reden"])
        self.assertEqual(wachtrij.read_text(encoding="utf-8"), ruw)

    def test_2044_met_lege_wachtrij_gebeurt_er_niets(self):
        uit = foutherstel.handmatige_herkansing(self.map / "leeg.jsonl")
        self.assertEqual(uit["status"], "leeg")
        self.assertEqual(uit["gelukt"], [])

    # -- 2045 aantal herkansingen instellen --------------------------------

    def test_2045_stelt_het_aantal_in_en_leest_het_terug(self):
        beleid = self.map / "beleid.json"
        uit = foutherstel.aantal_herkansingen_instellen("Serie X", 4, beleid_pad=beleid)
        self.assertEqual(uit["status"], "ingesteld")
        self.assertEqual(foutherstel.herkans_beleid_voor("Serie X", beleid_pad=beleid), 4)

    def test_2045_weigert_een_negatief_aantal(self):
        beleid = self.map / "beleid.json"
        uit = foutherstel.aantal_herkansingen_instellen("Serie X", 0, beleid_pad=beleid)
        self.assertEqual(uit["status"], "geweigerd")
        self.assertFalse(beleid.is_file())

    def test_2045_standaardbeleid_zonder_instelling(self):
        self.assertEqual(foutherstel.herkans_beleid_voor("Nooit", beleid_pad=self.map / "nee.json"), 3)

    # -- 2046 overslaan en doorgaan ----------------------------------------

    def test_2046_slaat_het_probleembestand_over(self):
        uit = foutherstel.overslaan_en_doorgaan(["A.MOV", "B.MOV", "C.MOV"], "B.MOV")
        self.assertEqual(uit["status"], "overgeslagen")
        self.assertEqual(uit["overgeslagen"], "B.MOV")
        self.assertEqual(uit["doorgaan"], ["A.MOV", "C.MOV"])

    def test_2046_meldt_een_bestand_dat_niet_in_de_lijst_staat(self):
        uit = foutherstel.overslaan_en_doorgaan(["A.MOV"], "Z.MOV")
        self.assertEqual(uit["status"], "niet_in_lijst")
        self.assertIsNone(uit["overgeslagen"])

    # -- 2047 hersteladvies bij fout ---------------------------------------

    def test_2047_geeft_advies_bij_een_bekende_fout(self):
        uit = foutherstel.hersteladvies_bij_fout("leesfout")
        self.assertEqual(uit["status"], "advies")
        self.assertTrue(uit["advies"])
        self.assertTrue(uit["bron"])

    def test_2047_verzint_geen_advies_bij_een_onbekende_fout(self):
        uit = foutherstel.hersteladvies_bij_fout("maanstand")
        self.assertEqual(uit["status"], "onbekend")
        self.assertEqual(uit["advies"], "")
        self.assertIn("handleiding", uit["reden"])

    # -- 2048 gedeeltelijke inname hervatten -------------------------------

    def test_2048_hervat_bij_het_onbetrouwbare_bestand(self):
        journaal = self.map / "voortgang.jsonl"
        journaal.write_text(
            '{"bestand": "A001.MOV", "doel": "/mnt/a", "bron_bytes": 100, '
            '"gekopieerd": 100, "status": "klaar"}\n'
            '{"bestand": "A002.MOV", "doel": "/mnt/a", "bron_bytes": 200, '
            '"gekopieerd": 40, "status": "bezig"}\n',
            encoding="utf-8")
        uit = foutherstel.gedeeltelijke_inname_hervatten(journaal)
        self.assertEqual(uit["status"], "hervatten")
        self.assertEqual(uit["hervat_bij"], "A002.MOV")
        self.assertEqual(uit["klaar"], ["A001.MOV"])

    def test_2048_zonder_journaal_valt_er_niets_te_hervatten(self):
        uit = foutherstel.gedeeltelijke_inname_hervatten(self.map / "geen.jsonl")
        self.assertEqual(uit["status"], "geen_tussenstand")
        self.assertIsNone(uit["hervat_bij"])

    # -- 2049 foutbestand apart zetten -------------------------------------

    def test_2049_zet_het_bestand_met_notitie_apart(self):
        doelmap = self.map / "fouten"
        uit = foutherstel.foutbestand_apart_zetten(self.bestand, doelmap,
                                                   notitie="onleesbaar blok 3")
        self.assertEqual(uit["status"], "apart_gezet")
        self.assertFalse(self.bestand.exists())
        self.assertTrue((doelmap / "A001.MOV").is_file())
        notitie = Path(uit["notitie_pad"]).read_text(encoding="utf-8")
        self.assertIn("onleesbaar blok 3", notitie)

    def test_2049_meldt_een_ontbrekend_bestand(self):
        uit = foutherstel.foutbestand_apart_zetten(self.map / "weg.MOV", self.map / "fouten")
        self.assertEqual(uit["status"], "mislukt")
        self.assertIsNone(uit["apart"])

    # -- 2050 herkansingslogboek -------------------------------------------

    def test_2050_vat_het_logboek_per_bestand_samen(self):
        log = self.map / "log.jsonl"
        log.write_text(
            '{"bestand": "A.MOV", "gelukt": false, "moment": "2026-12-17T09:00:00+00:00"}\n'
            '{"bestand": "A.MOV", "gelukt": true, "moment": "2026-12-17T09:05:00+00:00"}\n',
            encoding="utf-8")
        uit = foutherstel.herkansingslogboek(log)
        self.assertEqual(uit["status"], "gevuld")
        self.assertEqual(uit["bestanden"][0]["pogingen"], 2)
        self.assertTrue(uit["bestanden"][0]["gelukt"])

    def test_2050_zonder_logboek_is_het_leeg(self):
        uit = foutherstel.herkansingslogboek(self.map / "geen.jsonl")
        self.assertEqual(uit["status"], "leeg")
        self.assertEqual(uit["bestanden"], [])

    # -- 2051 beschadigde bestanden opnieuw lezen --------------------------

    def test_2051_herkent_een_onveranderd_en_een_gewijzigd_bestand(self):
        goed = foutherstel.beschadigde_bestanden_opnieuw_lezen(
            self.bestand, verwachte_digest=_sha256(self.bestand))
        self.assertEqual(goed["status"], "onveranderd")
        fout = foutherstel.beschadigde_bestanden_opnieuw_lezen(
            self.bestand, verwachte_digest="00" * 32)
        self.assertEqual(fout["status"], "gewijzigd")

    def test_2051_zonder_eerdere_digest_verzint_niets(self):
        uit = foutherstel.beschadigde_bestanden_opnieuw_lezen(self.bestand)
        self.assertEqual(uit["status"], "niet_te_vergelijken")

    def test_2051_meldt_een_ontbrekend_bestand(self):
        uit = foutherstel.beschadigde_bestanden_opnieuw_lezen(self.map / "weg.MOV")
        self.assertEqual(uit["status"], "onleesbaar")

    # -- 2052 kaart opnieuw inlezen ----------------------------------------

    def test_2052_leest_de_kaartmap_opnieuw(self):
        (self.map / "sub").mkdir()
        (self.map / "sub" / "B.MOV").write_bytes(b"x" * 50)
        uit = foutherstel.kaart_opnieuw_inlezen(self.map)
        self.assertEqual(uit["status"], "gelezen")
        self.assertEqual(uit["aantal"], 2)  # A001.MOV + sub/B.MOV
        self.assertEqual(uit["bytes"], len(b"beeldmateriaal-nep") + 50)

    def test_2052_meldt_een_ontbrekende_kaart(self):
        uit = foutherstel.kaart_opnieuw_inlezen(self.map / "geen-kaart")
        self.assertEqual(uit["status"], "geen_kaart")
        self.assertEqual(uit["aantal"], 0)

    # -- 2053 nieuwe poging vanaf begin ------------------------------------

    def test_2053_wist_de_tussenstand_na_bevestiging(self):
        stage = self.map / "stage"
        stage.mkdir()
        (stage / ".werdens_incomplete.json").write_text("{}", encoding="utf-8")
        (stage / "deel").mkdir()
        uit = foutherstel.nieuwe_poging_vanaf_begin(stage, bevestig=True)
        self.assertEqual(uit["status"], "gewist")
        self.assertEqual(list(stage.iterdir()), [])
        self.assertTrue(stage.is_dir())

    def test_2053_zonder_bevestiging_wordt_niets_gewist(self):
        stage = self.map / "stage2"
        stage.mkdir()
        (stage / "deel.json").write_text("{}", encoding="utf-8")
        uit = foutherstel.nieuwe_poging_vanaf_begin(stage, bevestig=False)
        self.assertEqual(uit["status"], "geweigerd")
        self.assertTrue((stage / "deel.json").is_file())

    # -- 2054 blijvende fouten markeren ------------------------------------

    def test_2054_markeert_blijvende_fouten(self):
        historie = [{"bestand": "A.MOV", "pogingen": 4, "gelukt": False},
                    {"bestand": "B.MOV", "pogingen": 1, "gelukt": True},
                    {"bestand": "C.MOV", "pogingen": 1, "gelukt": False}]
        uit = foutherstel.blijvende_fouten_markeren(historie, grens=3)
        self.assertEqual(uit["status"], "gemarkeerd")
        self.assertEqual(uit["blijvend"], ["A.MOV"])
        self.assertEqual(uit["kansrijk"], ["B.MOV", "C.MOV"])

    def test_2054_zonder_blijvende_fouten(self):
        uit = foutherstel.blijvende_fouten_markeren(
            [{"bestand": "A.MOV", "pogingen": 1, "gelukt": True}], grens=3)
        self.assertEqual(uit["status"], "geen_blijvende")
        self.assertEqual(uit["blijvend"], [])

    # -- 2055 foutmelding met stappenplan ----------------------------------

    def test_2055_geeft_een_stappenplan_bij_een_bekende_fout(self):
        uit = foutherstel.foutmelding_met_stappenplan("leesfout")
        self.assertEqual(uit["status"], "stappenplan")
        self.assertTrue(uit["stappen"])

    def test_2055_verzint_geen_plan_bij_een_onbekende_fout(self):
        uit = foutherstel.foutmelding_met_stappenplan("kabouters")
        self.assertEqual(uit["status"], "onbekend")
        self.assertEqual(uit["stappen"], [])

    # -- 2056 terugval naar vorige versie ----------------------------------

    def test_2056_zet_de_vorige_instelling_terug(self):
        instelling = self.map / "instelling.json"
        instelling.write_text('{"lezer": "nieuwe-lezer", "instelling": "snel"}', encoding="utf-8")
        geschiedenis = self.map / "geschiedenis.jsonl"
        geschiedenis.write_text('{"lezer": "oude-lezer", "instelling": "veilig", '
                                '"moment": "2026-12-17T08:00:00+00:00"}\n', encoding="utf-8")
        uit = foutherstel.terugval_naar_vorige_versie(instelling, geschiedenis_pad=geschiedenis)
        self.assertEqual(uit["status"], "teruggezet")
        inhoud = foutherstel._lees_json(instelling)
        self.assertEqual(inhoud["lezer"], "oude-lezer")
        # de tussenliggende versie is bewaard
        self.assertGreaterEqual(len(foutherstel._lees_regels(geschiedenis)), 2)

    def test_2056_zonder_geschiedenis_valt_er_niets_terug_te_zetten(self):
        uit = foutherstel.terugval_naar_vorige_versie(self.map / "instelling.json",
                                                      geschiedenis_pad=self.map / "geen.jsonl")
        self.assertEqual(uit["status"], "geen_geschiedenis")
        self.assertIsNone(uit["teruggezet"])

    # -- 2057 herstelrapport per draaidag ----------------------------------

    def test_2057_vat_het_rapport_per_draaidag_samen(self):
        log = self.map / "log.jsonl"
        log.write_text(
            '{"bestand": "A.MOV", "gelukt": true, "moment": "2026-12-17T10:00:00+00:00"}\n'
            '{"bestand": "B.MOV", "gelukt": false, "moment": "2026-12-17T11:00:00+00:00"}\n'
            '{"bestand": "C.MOV", "gelukt": true, "moment": "2026-12-16T10:00:00+00:00"}\n',
            encoding="utf-8")
        uit = foutherstel.herstelrapport_per_draaidag(log, draaidag="2026-12-17")
        self.assertEqual(uit["status"], "gevuld")
        self.assertEqual(uit["aantal"], 2)
        self.assertEqual(uit["gelukt"], 1)
        self.assertEqual(uit["mislukt"], 1)

    def test_2057_zonder_regels_voor_die_dag(self):
        uit = foutherstel.herstelrapport_per_draaidag(self.map / "geen.jsonl",
                                                      draaidag="2026-12-17")
        self.assertEqual(uit["status"], "leeg")

    # -- 2058 automatische pauze bij fouten --------------------------------

    def test_2058_raadt_pauzeren_aan_bij_veel_fouten(self):
        uit = foutherstel.automatische_pauze_bij_fouten(5, drempel=5)
        self.assertEqual(uit["status"], "pauzeren")
        self.assertIn("pauzeer", uit["reden"])

    def test_2058_laat_doorgaan_bij_weinig_fouten(self):
        uit = foutherstel.automatische_pauze_bij_fouten(1, drempel=5)
        self.assertEqual(uit["status"], "doorgaan")
        self.assertEqual(uit["reden"], "")

    # -- 2059 controle na herstel ------------------------------------------

    def test_2059_geeft_een_goed_hersteld_bestand_vrij(self):
        uit = foutherstel.controle_na_herstel(self.bestand,
                                              verwachte_digest=_sha256(self.bestand))
        self.assertEqual(uit["status"], "vrijgegeven")

    def test_2059_weigert_een_bestand_met_verkeerde_digest(self):
        uit = foutherstel.controle_na_herstel(self.bestand, verwachte_digest="00" * 32)
        self.assertEqual(uit["status"], "geweigerd")

    def test_2059_weigert_zonder_verwachte_digest(self):
        uit = foutherstel.controle_na_herstel(self.bestand)
        self.assertEqual(uit["status"], "geweigerd")
        self.assertIn("geen verwachte", uit["reden"])

    def test_2059_weigert_een_ontbrekend_bestand(self):
        uit = foutherstel.controle_na_herstel(self.map / "weg.MOV",
                                              verwachte_digest="00" * 32)
        self.assertEqual(uit["status"], "geweigerd")

    # -- 2060 hersteladvies per kaarttype ----------------------------------

    def test_2060_geeft_advies_en_onthoudt_een_werkte_lezer(self):
        register = self.map / "register.jsonl"
        uit = foutherstel.hersteladvies_per_kaarttype("CFexpress", register_pad=register,
                                                      werkte_lezer="Type B via TB3")
        self.assertEqual(uit["status"], "advies")
        self.assertEqual(uit["lezer"], "Type B via TB3")
        # een tweede keer zonder melding komt de bewezen lezer uit het register
        tweede = foutherstel.hersteladvies_per_kaarttype("CFexpress", register_pad=register)
        self.assertEqual(tweede["lezer"], "Type B via TB3")
        self.assertIn("register", tweede["bron"])

    def test_2060_valt_terug_op_het_vaste_advies(self):
        uit = foutherstel.hersteladvies_per_kaarttype("SxS")
        self.assertEqual(uit["status"], "advies")
        self.assertIn("SxS", uit["lezer"])
        self.assertIn("vast advies", uit["bron"])

    def test_2060_meldt_een_onbekend_kaarttype(self):
        uit = foutherstel.hersteladvies_per_kaarttype("onbekend-type")
        self.assertEqual(uit["status"], "onbekend")
        self.assertEqual(uit["lezer"], "")

    # -- de module zelf ----------------------------------------------------

    def test_alle_twintig_opties_staan_er(self):
        self.assertEqual(len(foutherstel.OPTIES), 20)
        self.assertEqual([o[0] for o in foutherstel.OPTIES], list(range(2041, 2061)))

    def test_elke_uitkomst_heeft_status_bewijs_en_reden(self):
        uit = foutherstel.hersteladvies_bij_fout("leesfout")
        for sleutel in ("status", "bewijs", "reden"):
            self.assertIn(sleutel, uit)
        self.assertIsInstance(uit["bewijs"], list)

    def test_nog_na_te_gaan_heeft_altijd_een_onderdeel_en_reden(self):
        self.assertTrue(foutherstel.NOG_NA_TE_GAAN)
        for punt in foutherstel.NOG_NA_TE_GAAN:
            self.assertTrue(punt["onderdeel"])
            self.assertTrue(punt["reden"])


if __name__ == "__main__":
    unittest.main()
