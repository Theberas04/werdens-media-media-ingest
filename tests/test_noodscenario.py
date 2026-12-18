"""Tests voor groep DG (3000-boek 2161-2180): noodscenario's en rampenplan.

Elke optie wordt tegen echte gegevens getoetst: eerst het goede geval, daarna het
ontbrekende of foutieve geval (niets opgegeven, een verkeerde datum, een ruimte die
niet veilig is). Zo komt naar voren of een functie echt rekent of doet alsof.

Proefgegevens met paden worden met ``json.dumps`` geschreven en nooit in een
f-string geplakt: op Windows zijn de backslashes in een JSON-regel dan een
stuurteken en leest de functie niets, wat eerder een hele bouwpijplijn kostte.

De controlesom waarmee 2179 vergeleken wordt, komt uit een onafhankelijke
narekening met ``hashlib``, zodat een functie die een vaste waarde teruggeeft hier
niet doorheen komt.
"""
from __future__ import annotations

import hashlib
import json
import tempfile
import unittest
from pathlib import Path

from applicatie import noodscenario


def _sha256(pad: Path) -> str:
    """Een onafhankelijk nagerekende SHA-256, los van de module."""
    digest = hashlib.sha256()
    with pad.open("rb") as stroom:
        for blok in iter(lambda: stroom.read(65536), b""):
            digest.update(blok)
    return digest.hexdigest()


class NoodscenarioTest(unittest.TestCase):
    def setUp(self) -> None:
        self.map = Path(tempfile.mkdtemp())

    # -- 2161 rampenplan in de app -----------------------------------------

    def test_2161_geeft_het_volledige_rampenplan(self):
        uit = noodscenario.rampenplan_in_de_app()
        self.assertEqual(uit["status"], "beschikbaar")
        self.assertEqual(len(uit["situaties"]), 3)
        self.assertIn("brand", uit["situaties"])

    def test_2161_geeft_een_deelplan_per_situatie(self):
        uit = noodscenario.rampenplan_in_de_app(situatie="brand")
        self.assertEqual(uit["status"], "beschikbaar")
        self.assertTrue(uit["eerste_stappen"])
        self.assertTrue(uit["let_op"])

    def test_2161_meldt_een_onbekende_situatie(self):
        uit = noodscenario.rampenplan_in_de_app(situatie="meteoriet")
        self.assertEqual(uit["status"], "onbekend")
        self.assertEqual(uit["eerste_stappen"], [])
        self.assertIn("brand", uit["reden"])

    # -- 2162 noodprocedure per productie ----------------------------------

    def test_2162_legt_de_procedure_vast_en_leest_hem_terug(self):
        pad = self.map / "procedure.json"
        uit = noodscenario.noodprocedure_per_productie(
            "Serie X", contacten=[{"naam": "Piet", "rol": "productieleiding"}],
            stappen=["bel de leiding", "stel kaarten veilig"], pad=pad)
        self.assertEqual(uit["status"], "opgeslagen")
        self.assertTrue(uit["gecontroleerd"])
        self.assertTrue(pad.is_file())

    def test_2162_weigert_een_procedure_zonder_contacten(self):
        uit = noodscenario.noodprocedure_per_productie(
            "Serie X", contacten=[], stappen=["iets"], pad=self.map / "p.json")
        self.assertEqual(uit["status"], "geweigerd")
        self.assertFalse((self.map / "p.json").is_file())

    def test_2162_weigert_een_procedure_zonder_productie(self):
        uit = noodscenario.noodprocedure_per_productie(
            "", contacten=[{"naam": "Piet"}], stappen=["iets"])
        self.assertEqual(uit["status"], "geweigerd")

    # -- 2163 brand bij de opslag ------------------------------------------

    def test_2163_haalt_niets_uit_een_onveilige_ruimte(self):
        uit = noodscenario.brand_bij_de_opslag(
            [{"naam": "K1", "soort": "kaart"}], ruimte_veilig=False)
        self.assertEqual(uit["status"], "eerst_veiligheid")
        self.assertEqual(uit["volgorde"], [])

    def test_2163_zet_kaarten_voorop(self):
        uit = noodscenario.brand_bij_de_opslag(
            [{"naam": "S1", "soort": "schijf"}, {"naam": "K1", "soort": "kaart"}],
            ruimte_veilig=True)
        self.assertEqual(uit["status"], "prioriteit")
        self.assertEqual(uit["volgorde"], ["K1", "S1"])

    def test_2163_zonder_materiaal_gebeurt_er_niets(self):
        uit = noodscenario.brand_bij_de_opslag([], ruimte_veilig=True)
        self.assertEqual(uit["status"], "niets_te_doen")

    # -- 2164 waterschade protocol -----------------------------------------

    def test_2164_zet_droog_leesbaar_voorop(self):
        media = [{"naam": "nat-maar-leesbaar", "nat": True, "leesbaar": True},
                 {"naam": "nat-onleesbaar", "nat": True, "leesbaar": False},
                 {"naam": "droog", "nat": False, "leesbaar": True}]
        uit = noodscenario.waterschade_protocol(media)
        self.assertEqual(uit["status"], "protocol")
        self.assertEqual(uit["volgorde"][0], "droog")
        self.assertEqual(uit["volgorde"][-1], "nat-onleesbaar")
        self.assertEqual(uit["nat_onleesbaar"], ["nat-onleesbaar"])

    def test_2164_zonder_media_niets_te_doen(self):
        uit = noodscenario.waterschade_protocol([])
        self.assertEqual(uit["status"], "niets_te_doen")

    # -- 2165 evacuatie van materiaal --------------------------------------

    def test_2165_zet_kaarten_voor_apparatuur(self):
        uit = noodscenario.evacuatie_van_materiaal(
            [{"naam": "camera", "soort": "apparatuur"}, {"naam": "kaart", "soort": "kaart"}])
        self.assertEqual(uit["status"], "checklist")
        self.assertEqual([r["naam"] for r in uit["checklist"]], ["kaart", "camera"])

    def test_2165_laat_een_eigen_prioriteit_voorgaan(self):
        uit = noodscenario.evacuatie_van_materiaal(
            [{"naam": "kaart", "soort": "kaart"},
             {"naam": "papieren", "soort": "overig", "prioriteit": 0}])
        self.assertEqual(uit["checklist"][0]["naam"], "papieren")

    def test_2165_zonder_materiaal_is_de_checklist_leeg(self):
        uit = noodscenario.evacuatie_van_materiaal([])
        self.assertEqual(uit["status"], "leeg")

    # -- 2166 noodcontacten in app -----------------------------------------

    def test_2166_zet_hulpdiensten_voorop_en_meldt_ontbrekend_nummer(self):
        contacten = [{"naam": "Jan", "rol": "operator", "telefoon": "06-1"},
                     {"naam": "112", "rol": "hulpdienst", "telefoon": "112"},
                     {"naam": "Piet", "rol": "techniek", "telefoon": ""}]
        uit = noodscenario.noodcontacten_in_app(contacten)
        self.assertEqual(uit["status"], "beschikbaar")
        self.assertEqual(uit["contacten"][0]["naam"], "112")
        self.assertEqual(uit["onvolledig"], ["Piet"])

    def test_2166_zonder_contacten_is_de_lijst_leeg(self):
        uit = noodscenario.noodcontacten_in_app([])
        self.assertEqual(uit["status"], "leeg")

    # -- 2167 uitwijklocatie instellen -------------------------------------

    def test_2167_weigert_een_uitwijklocatie_gelijk_aan_de_hoofdlocatie(self):
        uit = noodscenario.uitwijklocatie_instellen("Studio A", "Studio A")
        self.assertEqual(uit["status"], "geweigerd")

    def test_2167_legt_de_uitwijklocatie_vast(self):
        pad = self.map / "uitwijk.json"
        uit = noodscenario.uitwijklocatie_instellen("Studio A", "Loods B", pad=pad)
        self.assertEqual(uit["status"], "ingesteld")
        inhoud = noodscenario._lees_json(pad)
        self.assertEqual(inhoud["uitwijklocatie"], "Loods B")

    def test_2167_weigert_een_lege_uitwijklocatie(self):
        uit = noodscenario.uitwijklocatie_instellen("Studio A", "")
        self.assertEqual(uit["status"], "geweigerd")

    # -- 2168 herstelplan na ramp ------------------------------------------

    def test_2168_zonder_tussenstand_valt_er_niets_te_hervatten(self):
        uit = noodscenario.herstelplan_na_ramp()
        self.assertEqual(uit["status"], "geen_tussenstand")
        self.assertIsNone(uit["hervat_bij"])

    def test_2168_hervat_bij_het_onbetrouwbare_bestand(self):
        # json.dumps en niet een met de hand geschreven regel: een Windows-pad in een
        # JSON-regel is anders een stuurteken en dan leest de functie niets.
        journaal = self.map / "voortgang.jsonl"
        regels = [{"bestand": "A001.MOV", "doel": "/mnt/a", "bron_bytes": 100,
                   "gekopieerd": 100, "status": "klaar"},
                  {"bestand": "A002.MOV", "doel": "/mnt/a", "bron_bytes": 200,
                   "gekopieerd": 40, "status": "bezig"}]
        journaal.write_text("".join(json.dumps(r) + "\n" for r in regels), encoding="utf-8")
        uit = noodscenario.herstelplan_na_ramp(tussenstand=journaal)
        self.assertEqual(uit["status"], "hervatten")
        self.assertEqual(uit["hervat_bij"], "A002.MOV")
        self.assertEqual(uit["klaar"], ["A001.MOV"])

    def test_2168_meldt_dat_er_niets_te_hervatten_is(self):
        journaal = self.map / "klaar.jsonl"
        journaal.write_text(
            json.dumps({"bestand": "A001.MOV", "bron_bytes": 10, "gekopieerd": 10,
                        "status": "klaar"}) + "\n", encoding="utf-8")
        uit = noodscenario.herstelplan_na_ramp(tussenstand=journaal)
        self.assertEqual(uit["status"], "niets_te_hervatten")

    # -- 2169 back-upcrew inschakelen --------------------------------------

    def test_2169_roept_een_reserve_op_bij_uitval(self):
        team = [{"naam": "vast", "rol": "operator"},
                {"naam": "reserve", "rol": "operator", "reserve": True}]
        uit = noodscenario.back_upcrew_inschakelen(team, uitgevallen=["vast"])
        self.assertEqual(uit["status"], "volledig")
        self.assertEqual(uit["opgeroepen"], [{"rol": "operator", "naam": "reserve"}])

    def test_2169_meldt_een_ongedekte_rol(self):
        team = [{"naam": "vast", "rol": "operator"}]
        uit = noodscenario.back_upcrew_inschakelen(team, uitgevallen=["vast"])
        self.assertEqual(uit["status"], "tekort")
        self.assertEqual(uit["ongedekt"], ["operator"])

    def test_2169_zonder_uitval_is_er_niets_nodig(self):
        team = [{"naam": "vast", "rol": "operator"}]
        uit = noodscenario.back_upcrew_inschakelen(team, uitgevallen=[])
        self.assertEqual(uit["status"], "gedekt")

    # -- 2170 mobiele noodunit ---------------------------------------------

    def test_2170_meldt_ontbrekende_onderdelen(self):
        uit = noodscenario.mobiele_noodunit(
            onderdelen={"stroom": True, "kaartlezers": True, "opslag": False, "netwerk": False})
        self.assertEqual(uit["status"], "onvolledig")
        self.assertEqual(sorted(uit["ontbreekt"]), ["netwerk", "opslag"])

    def test_2170_een_complete_unit_is_gereed(self):
        compleet = {naam: True for naam in noodscenario.NOODUNIT_ONDERDELEN}
        uit = noodscenario.mobiele_noodunit(onderdelen=compleet)
        self.assertEqual(uit["status"], "gereed")
        self.assertEqual(uit["ontbreekt"], [])

    def test_2170_zonder_opgave_is_er_geen_oordeel(self):
        uit = noodscenario.mobiele_noodunit(onderdelen={})
        self.assertEqual(uit["status"], "onbekend")

    # -- 2171 draaiboek noodscenario ---------------------------------------

    def test_2171_geeft_het_draaiboek_van_een_situatie(self):
        uit = noodscenario.draaiboek_noodscenario("brand")
        self.assertEqual(uit["status"], "draaiboek")
        self.assertTrue(uit["eerste_minuten"])
        self.assertTrue(uit["daarna"])

    def test_2171_verzint_geen_draaiboek_bij_een_onbekende_situatie(self):
        uit = noodscenario.draaiboek_noodscenario("inslag")
        self.assertEqual(uit["status"], "onbekend")
        self.assertEqual(uit["eerste_minuten"], [])

    # -- 2172 prioriteiten bij ramp ----------------------------------------

    def test_2172_zet_uniek_niet_veiliggesteld_voorop(self):
        materiaal = [{"naam": "kopie", "soort": "kaart", "uniek": False, "veiliggesteld": True},
                     {"naam": "uniek", "soort": "schijf", "uniek": True, "veiliggesteld": False}]
        uit = noodscenario.prioriteiten_bij_ramp(materiaal)
        self.assertEqual(uit["status"], "prioriteit")
        self.assertEqual(uit["eerste"], ["uniek"])
        self.assertEqual(uit["volgorde"][0], "uniek")

    def test_2172_zonder_materiaal_is_de_lijst_leeg(self):
        uit = noodscenario.prioriteiten_bij_ramp([])
        self.assertEqual(uit["status"], "leeg")

    # -- 2173 offline noodmodus --------------------------------------------

    def test_2173_is_niet_nodig_als_het_netwerk_werkt(self):
        uit = noodscenario.offline_noodmodus(
            netwerk_beschikbaar=True, centrale_opslag_bereikbaar=True,
            lokale_vrije_ruimte_bytes=10, te_kopieren_bytes=1000)
        self.assertEqual(uit["status"], "niet_nodig")

    def test_2173_gaat_offline_door_als_de_ruimte_past(self):
        uit = noodscenario.offline_noodmodus(
            netwerk_beschikbaar=False, centrale_opslag_bereikbaar=False,
            lokale_vrije_ruimte_bytes=1000, te_kopieren_bytes=100)
        self.assertEqual(uit["status"], "offline_ingest")

    def test_2173_blokkeert_als_de_lokale_ruimte_tekortschiet(self):
        uit = noodscenario.offline_noodmodus(
            netwerk_beschikbaar=False, centrale_opslag_bereikbaar=False,
            lokale_vrije_ruimte_bytes=100, te_kopieren_bytes=1000)
        self.assertEqual(uit["status"], "geblokkeerd")
        self.assertGreater(uit["tekort_bytes"], 0)

    # -- 2174 samenkomen op noodlocatie ------------------------------------

    def test_2174_wijst_het_verzamelpunt_aan(self):
        uit = noodscenario.samenkomen_op_noodlocatie(
            [{"naam": "set", "verzamelpunt": False}, {"naam": "parkeerplaats", "verzamelpunt": True}])
        self.assertEqual(uit["status"], "bepaald")
        self.assertEqual(uit["verzamelpunt"], "parkeerplaats")

    def test_2174_weigert_de_set_als_verzamelpunt(self):
        uit = noodscenario.samenkomen_op_noodlocatie(
            [{"naam": "set", "verzamelpunt": True}], set_locatie="set")
        self.assertEqual(uit["status"], "geweigerd")

    def test_2174_zonder_verzamelpunt_meldt_het_ontbreken(self):
        uit = noodscenario.samenkomen_op_noodlocatie([{"naam": "set", "verzamelpunt": False}])
        self.assertEqual(uit["status"], "geen_verzamelpunt")

    # -- 2175 kerngegevens mee naar buiten ---------------------------------

    def test_2175_kiest_op_belangrijkheid_binnen_de_ruimte(self):
        gegevens = [{"naam": "groot-belangrijk", "bytes": 800, "belangrijkheid": 10},
                    {"naam": "klein", "bytes": 100, "belangrijkheid": 5},
                    {"naam": "past-niet", "bytes": 900, "belangrijkheid": 1}]
        uit = noodscenario.kerngegevens_mee_naar_uit(gegevens, draagbaar_bytes=1000)
        self.assertEqual(uit["status"], "samengesteld")
        self.assertEqual(uit["meegenomen"][0], "groot-belangrijk")
        self.assertIn("past-niet", uit["achtergelaten"])

    def test_2175_zonder_gegevens_is_er_niets_te_kiezen(self):
        uit = noodscenario.kerngegevens_mee_naar_uit([], draagbaar_bytes=1000)
        self.assertEqual(uit["status"], "leeg")

    # -- 2176 oefening vastleggen ------------------------------------------

    def test_2176_legt_een_oefening_vast_en_toont_het_overzicht(self):
        pad = self.map / "oefeningen.jsonl"
        uit = noodscenario.oefening_vastleggen(
            "2026-12-01", ["kaarten te laat veiliggesteld"], pad=pad)
        self.assertEqual(uit["status"], "vastgelegd")
        overzicht = noodscenario.oefeningen_overzicht(pad)
        self.assertEqual(overzicht["status"], "gevuld")
        self.assertEqual(overzicht["oefeningen"][0]["datum"], "2026-12-01")

    def test_2176_weigert_een_onleesbare_datum(self):
        uit = noodscenario.oefening_vastleggen("1 december", [])
        self.assertEqual(uit["status"], "geweigerd")

    def test_2176_leeg_overzicht_zonder_bestand(self):
        uit = noodscenario.oefeningen_overzicht(self.map / "geen.jsonl")
        self.assertEqual(uit["status"], "leeg")

    # -- 2177 noodscenario per klant ---------------------------------------

    def test_2177_legt_een_klantscenario_vast(self):
        pad = self.map / "klant.json"
        uit = noodscenario.noodscenario_per_klant(
            "Grote Klant", scenario={"stappen": ["bel de klant", "wijzig de locatie"]}, pad=pad)
        self.assertEqual(uit["status"], "vastgelegd")
        inhoud = noodscenario._lees_json(pad)
        self.assertEqual(inhoud["klant"], "Grote Klant")

    def test_2177_weigert_een_leeg_scenario(self):
        uit = noodscenario.noodscenario_per_klant("Grote Klant", scenario={"stappen": []})
        self.assertEqual(uit["status"], "geweigerd")

    def test_2177_weigert_een_ontbrekende_klant(self):
        uit = noodscenario.noodscenario_per_klant("", scenario="iets")
        self.assertEqual(uit["status"], "geweigerd")

    # -- 2178 contactboom bij calamiteit -----------------------------------

    def test_2178_belt_de_kinderen_van_de_wortel(self):
        boom = [{"naam": "A", "belt": ["B", "C"]}, {"naam": "B", "belt": ["D"]}]
        uit = noodscenario.contactboom_bij_calamiteit(boom, bereikte=["A"])
        self.assertEqual(uit["status"], "aanroepen")
        self.assertEqual(uit["aanroepen"], ["B", "C"])

    def test_2178_begint_bij_de_wortel_als_die_nog_niet_bereikt_is(self):
        boom = [{"naam": "A", "belt": ["B"]}, {"naam": "B", "belt": ["C"]}]
        uit = noodscenario.contactboom_bij_calamiteit(boom, bereikte=[])
        self.assertEqual(uit["aanroepen"], ["A"])

    def test_2178_is_rond_als_iedereen_bereikt_is(self):
        boom = [{"naam": "A", "belt": ["B"]}, {"naam": "B", "belt": ["C"]}]
        uit = noodscenario.contactboom_bij_calamiteit(boom, bereikte=["A", "B", "C"])
        self.assertEqual(uit["status"], "rond")

    def test_2178_zonder_boom_is_er_niets(self):
        uit = noodscenario.contactboom_bij_calamiteit([])
        self.assertEqual(uit["status"], "leeg")

    # -- 2179 herstel na brandschade ---------------------------------------

    def test_2179_leest_de_media_en_meldt_onleesbaar(self):
        heel = self.map / "schijf.img"
        heel.write_bytes(b"materiaal")
        uit = noodscenario.herstel_na_brandschade([heel, self.map / "weg.img"])
        self.assertEqual(uit["status"], "gedocumenteerd")
        self.assertEqual(uit["media"][0]["digest"], _sha256(heel))
        self.assertTrue(uit["media"][0]["leesbaar"])
        self.assertEqual(len(uit["onleesbaar"]), 1)

    def test_2179_zonder_media_is_de_lijst_leeg(self):
        uit = noodscenario.herstel_na_brandschade([])
        self.assertEqual(uit["status"], "leeg")

    # -- 2180 evaluatie na incident ----------------------------------------

    def test_2180_legt_een_evaluatie_vast(self):
        pad = self.map / "evaluaties.jsonl"
        uit = noodscenario.evaluatie_na_incident(
            "brand magazijn", bevindingen=["kaarten te laat weg"],
            verbeterpunten=["kaarten bij de deur leggen"], pad=pad)
        self.assertEqual(uit["status"], "vastgelegd")
        overzicht = noodscenario.evaluaties_overzicht(pad)
        self.assertEqual(overzicht["status"], "gevuld")
        self.assertEqual(overzicht["evaluaties"][0]["incident"], "brand magazijn")

    def test_2180_meldt_een_evaluatie_zonder_verbeterpunten(self):
        uit = noodscenario.evaluatie_na_incident(
            "kleine brand", bevindingen=["goed gegaan"], verbeterpunten=[])
        self.assertEqual(uit["status"], "vastgelegd")
        self.assertIn("verbeterpunten", uit["reden"])

    def test_2180_weigert_een_evaluatie_zonder_incident(self):
        uit = noodscenario.evaluatie_na_incident("", bevindingen=[], verbeterpunten=[])
        self.assertEqual(uit["status"], "geweigerd")

    # -- de module zelf ----------------------------------------------------

    def test_alle_twintig_opties_staan_er(self):
        self.assertEqual(len(noodscenario.OPTIES), 20)
        self.assertEqual([o[0] for o in noodscenario.OPTIES], list(range(2161, 2181)))

    def test_elke_optie_wijst_naar_een_bestaande_functie(self):
        for nummer, _titel, functie in noodscenario.OPTIES:
            with self.subTest(nummer=nummer):
                self.assertTrue(callable(getattr(noodscenario, functie, None)),
                                f"functie {functie} ontbreekt")

    def test_elke_uitkomst_heeft_de_vaste_vorm(self):
        uit = noodscenario.rampenplan_in_de_app()
        for sleutel in ("nummer", "status", "bewijs", "reden"):
            self.assertIn(sleutel, uit)
        self.assertIsInstance(uit["bewijs"], list)

    def test_nog_na_te_gaan_heeft_altijd_een_onderwerp_en_een_reden(self):
        self.assertTrue(noodscenario.NOG_NA_TE_GAAN)
        for punt in noodscenario.NOG_NA_TE_GAAN:
            self.assertTrue(punt["onderwerp"])
            self.assertTrue(punt["waarom"])

    def test_beschrijf_noemt_de_opties(self):
        tekst = noodscenario.beschrijf()
        self.assertIn("2161", tekst)
        self.assertIn("2180", tekst)


if __name__ == "__main__":
    unittest.main()
