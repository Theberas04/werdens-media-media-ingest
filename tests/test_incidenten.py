"""Tests voor groep EC (3000-boek 2601-2620): storingen en incidenten vastleggen.

Elke optie wordt tegen een echt tijdelijke map en een echt incidentenregister getoetst:
eerst het goede geval, daarna het ontbrekende of foutieve geval (geen register, onbekende
code, onleesbaar tijdstip, ontbrekend adres). Zo komt naar voren of de functie iets verzint
of eerlijk blijft.

Waar een functie een andere module van de repo aanroept (het onderhoudslog, het verzegelde
logboek, de tussenstand van de ingest), wordt dat echte effect nagegaan en niet aangenomen.
Het versturen van een bericht gebeurt met een nepopener, zodat er in een proef niets het
netwerk op gaat.

Proefgegevens worden met ``json.dumps`` opgebouwd en niet met een f-string: een pad in een
met de hand geschreven JSON-regel is op Windows een stuurteken en dat kostte eerder een
hele bouwpijplijn.
"""
from __future__ import annotations

import json
import tempfile
import unittest
from pathlib import Path

from applicatie import incidenten


class _NepAntwoord:
    """Een nepartwoord op een HTTP-verzoek, zodat er niets het netwerk op gaat."""

    def __init__(self, status: int = 200, lichaam: str = "ok"):
        self.status = status
        self._lichaam = lichaam

    def read(self) -> bytes:
        return self._lichaam.encode("utf-8")

    def __enter__(self) -> "_NepAntwoord":
        return self

    def __exit__(self, *uitzondering) -> bool:
        return False


def _nep_opener(status: int = 200, lichaam: str = "ok"):
    def opener(verzoek, timeout=None):
        return _NepAntwoord(status, lichaam)
    return opener


def _schrijf_register(pad: Path, incidenten_lijst: list) -> None:
    """Zet een register neer; met json.dumps, nooit met een f-string en een pad erin."""
    volgnummer = max([int(i.get("id", 0)) for i in incidenten_lijst], default=0)
    pad.write_text(json.dumps({"volgnummer": volgnummer, "incidenten": incidenten_lijst},
                              ensure_ascii=False), encoding="utf-8")


def _lees_register(pad: Path) -> dict:
    return json.loads(pad.read_text(encoding="utf-8"))


def _incident(id_: int, **velden) -> dict:
    basis = {"id": id_, "kaart": "A001", "machine": "koffer-01",
             "moment": "2026-12-17T10:00:00+00:00", "omschrijving": "test",
             "soort": "kaartlezer", "ernst": "ernstig", "status": "open",
             "herstelacties": [], "reproduceerstappen": [], "afgehandeld_moment": None}
    basis.update(velden)
    return basis


class IncidentenTest(unittest.TestCase):
    def setUp(self) -> None:
        self.map = Path(tempfile.mkdtemp())
        self.register = self.map / "incidenten.json"

    # -- 2601 storingsticket per kaart ---------------------------------------

    def test_2601_maakt_een_ticket_met_een_oplopend_id(self):
        eerste = incidenten.storingsticket_per_kaart("A001", "kaart valt weg",
                                                      register_pad=self.register)
        self.assertEqual(eerste["status"], "aangemaakt")
        self.assertEqual(eerste["id"], 1)
        tweede = incidenten.storingsticket_per_kaart("A002", "leesfout",
                                                      register_pad=self.register)
        self.assertEqual(tweede["id"], 2)
        self.assertEqual(len(_lees_register(self.register)["incidenten"]), 2)

    def test_2601_weigert_een_ticket_zonder_kaart_of_omschrijving(self):
        zonder_kaart = incidenten.storingsticket_per_kaart("", "iets", register_pad=self.register)
        self.assertEqual(zonder_kaart["status"], "geweigerd")
        zonder_tekst = incidenten.storingsticket_per_kaart("A001", "  ", register_pad=self.register)
        self.assertEqual(zonder_tekst["status"], "geweigerd")
        self.assertFalse(self.register.is_file())

    def test_2601_legt_het_ticket_ook_in_het_verzegelde_logboek(self):
        from applicatie.audittrail import Logboek

        log = self.map / "audittrail.jsonl"
        uit = incidenten.storingsticket_per_kaart("A001", "kaart valt weg",
                                                   register_pad=self.register,
                                                   audittrail_pad=log)
        self.assertEqual(uit["status"], "aangemaakt")
        self.assertTrue(log.is_file())
        regels = Logboek(log).regels()
        self.assertEqual(len(regels), 1)
        self.assertEqual(regels[0]["action"], "storing gemeld")
        self.assertTrue(Logboek(log).controleer()["ok"])

    # -- 2602 foutcode bij inname --------------------------------------------

    def test_2602_geeft_uitleg_bij_een_bestaande_code(self):
        uit = incidenten.foutcode_bij_inname("E-SCHIJF")
        self.assertEqual(uit["status"], "code")
        self.assertEqual(uit["soort"], "schijf")
        self.assertTrue(uit["uitleg"])

    def test_2602_verzint_geen_uitleg_bij_een_onbekende_code(self):
        uit = incidenten.foutcode_bij_inname("E-ALIENS")
        self.assertEqual(uit["status"], "onbekend")
        self.assertEqual(uit["uitleg"], "")
        self.assertTrue(uit["bekend"])

    def test_2602_geeft_de_codes_van_een_soort(self):
        uit = incidenten.foutcode_bij_inname(soort="netwerk")
        self.assertEqual(uit["status"], "codes")
        self.assertTrue(all(c["code"] for c in uit["codes"]))

    # -- 2603 escalatieladder bij storing ------------------------------------

    def test_2603_schuift_door_naar_het_juiste_niveau(self):
        uit = incidenten.escalatieladder_bij_storing(
            "2026-12-17T10:00:00+00:00", nu="2026-12-17T11:30:00+00:00")
        self.assertEqual(uit["status"], "bepaald")
        self.assertEqual(uit["bij"]["niveau"], 4)
        self.assertIsNone(uit["volgende"])
        self.assertEqual(uit["verstreken_seconden"], 5400.0)

    def test_2603_blijft_op_niveau_een_zonder_wachttijd(self):
        uit = incidenten.escalatieladder_bij_storing(
            "2026-12-17T10:00:00+00:00", nu="2026-12-17T10:00:30+00:00")
        self.assertEqual(uit["bij"]["niveau"], 1)
        self.assertEqual(uit["volgende"]["niveau"], 2)

    def test_2603_zonder_leesbaar_tijdstip_wordt_er_niets_gegokt(self):
        uit = incidenten.escalatieladder_bij_storing("geen-tijd")
        self.assertEqual(uit["status"], "onbekend")
        self.assertIsNone(uit["bij"])

    # -- 2604 incidenttijdlijn opbouwen --------------------------------------

    def test_2604_zet_de_gebeurtenissen_op_tijd(self):
        incident = _incident(1,
                             herstelacties=[{"moment": "2026-12-17T12:00:00+00:00",
                                             "notitie": "lezer omgewisseld"},
                                            {"moment": "2026-12-17T11:00:00+00:00",
                                             "notitie": "kabel nagelopen"}],
                             afgehandeld_moment="2026-12-17T13:00:00+00:00")
        uit = incidenten.incidenttijdlijn_opbouwen(incident)
        self.assertEqual(uit["status"], "tijdlijn")
        momenten = [item["moment"] for item in uit["tijdlijn"]]
        self.assertEqual(momenten, sorted(momenten))
        self.assertEqual(uit["tijdlijn"][0]["soort"], "melding")
        self.assertEqual(uit["tijdlijn"][-1]["soort"], "afgehandeld")

    def test_2604_zonder_leesbare_gebeurtenissen_is_de_tijdlijn_leeg(self):
        uit = incidenten.incidenttijdlijn_opbouwen({"moment": "raar",
                                                    "herstelacties": [{"moment": "ook raar"}]})
        self.assertEqual(uit["status"], "leeg")
        self.assertEqual(uit["tijdlijn"], [])

    # -- 2605 lezerstoring herkennen -----------------------------------------

    def test_2605_herkent_een_weggevallen_lezer_met_de_duur(self):
        reeks = [
            {"lezer": "L1", "aanwezig": True, "moment": "2026-12-17T10:00:00+00:00"},
            {"lezer": "L1", "aanwezig": False, "moment": "2026-12-17T10:01:00+00:00"},
            {"lezer": "L1", "aanwezig": True, "moment": "2026-12-17T10:03:00+00:00"},
        ]
        uit = incidenten.lezerstoring_herkennen(reeks)
        self.assertEqual(uit["status"], "storing")
        self.assertEqual(uit["storingen"][0]["lezer"], "L1")
        self.assertEqual(uit["storingen"][0]["duur_seconden"], 120.0)

    def test_2605_zonder_uitval_gebeurt_er_niets(self):
        uit = incidenten.lezerstoring_herkennen(
            [{"lezer": "L1", "aanwezig": True, "moment": "2026-12-17T10:00:00+00:00"}])
        self.assertEqual(uit["status"], "geen_storing")

    def test_2605_meldt_een_lezer_die_niet_terugkwam(self):
        reeks = [
            {"lezer": "L1", "aanwezig": True, "moment": "2026-12-17T10:00:00+00:00"},
            {"lezer": "L1", "aanwezig": False, "moment": "2026-12-17T10:01:00+00:00"},
        ]
        uit = incidenten.lezerstoring_herkennen(reeks)
        self.assertEqual(uit["open_gebleven"], ["L1"])
        self.assertIn("kwamen niet terug", uit["reden"])

    # -- 2606 schijffout doorgeven -------------------------------------------

    def test_2606_legt_een_schijffout_met_bestand_vast(self):
        uit = incidenten.schijffout_doorgeven("ssd-b", "A001.MOV", "Input/output error",
                                              register_pad=self.register)
        self.assertEqual(uit["nummer"], 2606)
        self.assertEqual(uit["status"], "aangemaakt")
        register = _lees_register(self.register)
        self.assertEqual(register["incidenten"][0]["soort"], "schijf")
        self.assertIn("A001.MOV", register["incidenten"][0]["omschrijving"])

    def test_2606_weigert_zonder_schijf_of_bestand(self):
        uit = incidenten.schijffout_doorgeven("", "", "fout", register_pad=self.register)
        self.assertEqual(uit["status"], "geweigerd")

    # -- 2607 stroomuitval herstartlog ---------------------------------------

    def test_2607_leest_de_tussenstand_en_hervat(self):
        journaal = self.map / "voortgang.jsonl"
        journaal.write_text(
            json.dumps({"bestand": "A.MOV", "doel": "/mnt/a", "bron_bytes": 100,
                        "gekopieerd": 100, "status": "klaar"}) + "\n"
            + json.dumps({"bestand": "B.MOV", "doel": "/mnt/a", "bron_bytes": 200,
                          "gekopieerd": 40, "status": "bezig"}) + "\n",
            encoding="utf-8")
        uit = incidenten.stroomuitval_herstartlog(journaal)
        self.assertEqual(uit["status"], "hervat")
        self.assertEqual(uit["hervat_bij"], "B.MOV")
        self.assertEqual(uit["klaar"], ["A.MOV"])

    def test_2607_zonder_journaal_valt_er_niets_te_hervatten(self):
        uit = incidenten.stroomuitval_herstartlog(self.map / "geen.jsonl")
        self.assertEqual(uit["status"], "geen_tussenstand")
        self.assertIsNone(uit["hervat_bij"])

    # -- 2608 netwerkstoring melden ------------------------------------------

    def test_2608_registreert_de_storing_met_de_duur(self):
        uit = incidenten.netwerkstoring_melden(
            "nas-01", register_pad=self.register,
            van="2026-12-17T10:00:00+00:00", tot="2026-12-17T10:05:00+00:00")
        self.assertEqual(uit["nummer"], 2608)
        self.assertEqual(uit["duur_seconden"], 300.0)
        self.assertEqual(_lees_register(self.register)["incidenten"][0]["soort"], "netwerk")

    def test_2608_zonder_eindtijd_blijft_de_duur_open(self):
        uit = incidenten.netwerkstoring_melden(
            "nas-01", register_pad=self.register, van="2026-12-17T10:00:00+00:00")
        self.assertIsNone(uit["duur_seconden"])
        self.assertIn("niet te bepalen", uit["reden"])

    # -- 2609 storingen ordenen op soort -------------------------------------

    def test_2609_verdeelt_de_incidenten_over_de_vakken(self):
        uit = incidenten.storingen_ordenen_op_soort(
            [_incident(1, soort="schijf"), _incident(2, soort="schijf"),
             _incident(3, soort="netwerk")])
        self.assertEqual(uit["aantallen"]["schijf"], 2)
        self.assertEqual(uit["aantallen"]["netwerk"], 1)
        self.assertEqual(uit["meeste"], "schijf")

    def test_2609_een_onbekende_soort_komt_in_overig(self):
        uit = incidenten.storingen_ordenen_op_soort([_incident(1, soort="onzin")])
        self.assertEqual(uit["aantallen"]["overig"], 1)

    # -- 2610 ernstniveau per incident ---------------------------------------

    def test_2610_geeft_het_niveau_en_de_rang(self):
        uit = incidenten.ernstniveau_per_incident({"id": 7, "ernst": "kritiek"})
        self.assertEqual(uit["ernst"], "kritiek")
        self.assertEqual(uit["rang"], 2)
        self.assertEqual(uit["id"], 7)

    def test_2610_weigert_een_onbekend_niveau(self):
        uit = incidenten.ernstniveau_per_incident("rampzalig")
        self.assertEqual(uit["status"], "onbekend")
        self.assertIsNone(uit["rang"])

    # -- 2611 herstelactie vastleggen ----------------------------------------

    def test_2611_hangt_een_herstelactie_aan_het_incident(self):
        _schrijf_register(self.register, [_incident(1)])
        uit = incidenten.herstelactie_vastleggen(1, "lezer omgewisseld",
                                                 register_pad=self.register)
        self.assertEqual(uit["status"], "vastgelegd")
        register = _lees_register(self.register)
        self.assertEqual(register["incidenten"][0]["herstelacties"][0]["notitie"],
                         "lezer omgewisseld")

    def test_2611_meldt_een_onbekend_incident(self):
        uit = incidenten.herstelactie_vastleggen(99, "iets", register_pad=self.register)
        self.assertEqual(uit["status"], "onbekend")

    def test_2611_weigert_een_lege_notitie(self):
        uit = incidenten.herstelactie_vastleggen(1, "  ", register_pad=self.register)
        self.assertEqual(uit["status"], "geweigerd")

    # -- 2612 reproduceerstappen bewaren -------------------------------------

    def test_2612_bewaart_de_stappen_bij_het_incident(self):
        _schrijf_register(self.register, [_incident(1)])
        uit = incidenten.reproduceerstappen_bewaren(1, ["kaart insteken", "bestand openen"],
                                                    register_pad=self.register)
        self.assertEqual(uit["stappen"], ["kaart insteken", "bestand openen"])
        register = _lees_register(self.register)
        self.assertEqual(register["incidenten"][0]["reproduceerstappen"],
                         ["kaart insteken", "bestand openen"])

    def test_2612_weigert_een_lege_reeks(self):
        uit = incidenten.reproduceerstappen_bewaren(1, [], register_pad=self.register)
        self.assertEqual(uit["status"], "geweigerd")

    # -- 2613 storingsmelding per bericht ------------------------------------

    def test_2613_stuurt_een_kritieke_storing_als_bericht(self):
        uit = incidenten.storingsmelding_per_bericht(
            _incident(1, ernst="kritiek", omschrijving="lezer weg"),
            adres="http://voorbeeld/meld", opener=_nep_opener(200))
        self.assertEqual(uit["status"], "verzonden")
        self.assertTrue(uit["verstuurd"])

    def test_2613_stuurt_een_lichte_storing_niet(self):
        uit = incidenten.storingsmelding_per_bericht(
            _incident(1, ernst="hinderlijk"), adres="http://voorbeeld/meld",
            opener=_nep_opener(200))
        self.assertEqual(uit["status"], "niet_kritiek")
        self.assertFalse(uit["verstuurd"])

    def test_2613_zonder_adres_wordt_niets_verstuurd(self):
        uit = incidenten.storingsmelding_per_bericht(_incident(1, ernst="kritiek"), adres="")
        self.assertEqual(uit["status"], "niet_verzonden")
        self.assertFalse(uit["verstuurd"])

    # -- 2614 dashboard voor incidenten --------------------------------------

    def test_2614_telt_open_en_afgehandeld_per_machine_en_dag(self):
        uit = incidenten.dashboard_voor_incidenten([
            _incident(1, machine="koffer-01", status="open"),
            _incident(2, machine="koffer-01", status="afgehandeld"),
            _incident(3, machine="koffer-02", status="open"),
        ])
        self.assertEqual(uit["per_machine"]["koffer-01"], {"open": 1, "afgehandeld": 1})
        self.assertEqual(uit["per_dag"]["2026-12-17"]["open"], 2)
        self.assertEqual(len(uit["open"]), 2)

    def test_2614_zonder_incidenten_is_het_dashboard_leeg(self):
        uit = incidenten.dashboard_voor_incidenten([])
        self.assertEqual(uit["status"], "leeg")

    # -- 2615 wekelijks storingsoverzicht ------------------------------------

    def test_2615_berekent_de_gemiddelde_hersteltijd_uit_echte_tijden(self):
        uit = incidenten.wekelijks_storingsoverzicht([
            _incident(1, moment="2026-12-17T10:00:00+00:00",
                      afgehandeld_moment="2026-12-17T10:05:00+00:00", status="afgehandeld"),
            _incident(2, moment="2026-12-17T11:00:00+00:00",
                      afgehandeld_moment="2026-12-17T11:05:00+00:00", status="afgehandeld"),
        ])
        self.assertEqual(uit["gemiddelde_hersteltijd"], 300.0)
        self.assertEqual(uit["aantal"], 2)

    def test_2615_zonder_afgehandelde_incidenten_verzint_geen_hersteltijd(self):
        uit = incidenten.wekelijks_storingsoverzicht([_incident(1)])
        self.assertIsNone(uit["gemiddelde_hersteltijd"])
        self.assertIn("gemiddelde hersteltijd", uit["reden"].casefold())

    def test_2615_filtert_op_de_periode(self):
        uit = incidenten.wekelijks_storingsoverzicht(
            [_incident(1, moment="2026-12-10T10:00:00+00:00"),
             _incident(2, moment="2026-12-17T10:00:00+00:00")],
            vanaf="2026-12-15", tot="2026-12-18")
        self.assertEqual(uit["aantal"], 1)

    # -- 2616 onderhoudsmelding koppelen -------------------------------------

    def test_2616_zet_de_storing_in_het_onderhoudslog(self):
        from werkspoor.onderhoud import Onderhoudslog

        log = self.map / "onderhoud.jsonl"
        uit = incidenten.onderhoudsmelding_koppelen(
            _incident(1, soort="schijf", omschrijving="slechte sector"),
            onderhoud_log_pad=log, wie="Tom", opmerking="schijf nalopen")
        self.assertEqual(uit["status"], "gekoppeld")
        regels = Onderhoudslog(log).regels()
        self.assertEqual(len(regels), 1)
        self.assertIn("incident 1", regels[0]["wat"])
        self.assertEqual(regels[0]["wie"], "Tom")

    def test_2616_weigert_zonder_incident(self):
        uit = incidenten.onderhoudsmelding_koppelen(
            None, onderhoud_log_pad=self.map / "o.jsonl", wie="Tom")
        self.assertEqual(uit["status"], "geweigerd")

    # -- 2617 storing aan de klant melden ------------------------------------

    def test_2617_stelt_een_melding_op_en_stuurt_die(self):
        uit = incidenten.storing_aan_klant_melden(
            _incident(1, kaart="A001"), klant="Omroep X", adres="http://voorbeeld/klant",
            opener=_nep_opener(200))
        self.assertEqual(uit["status"], "verzonden")
        self.assertIn("Omroep X", uit["bericht"])
        self.assertNotIn("uur", uit["bericht"].casefold())

    def test_2617_zonder_adres_wordt_de_melding_niet_verstuurd(self):
        uit = incidenten.storing_aan_klant_melden(_incident(1), klant="Omroep X", adres="")
        self.assertEqual(uit["status"], "niet_verzonden")
        self.assertTrue(uit["bericht"])

    # -- 2618 storingsrapport genereren --------------------------------------

    def test_2618_schrijft_een_rapport_met_de_incidenten(self):
        doel = self.map / "storingsrapport.txt"
        uit = incidenten.storingsrapport_genereren(
            doel, incidenten=[_incident(1, omschrijving="leesfout"),
                              _incident(2, omschrijving="netwerk weg", soort="netwerk")])
        self.assertEqual(uit["status"], "geschreven")
        self.assertEqual(uit["aantal"], 2)
        inhoud = doel.read_text(encoding="utf-8")
        self.assertIn("STORINGSRAPPORT", inhoud)
        self.assertIn("leesfout", inhoud)

    def test_2618_zonder_incidenten_bevat_het_rapport_alleen_de_kop(self):
        doel = self.map / "leeg.txt"
        uit = incidenten.storingsrapport_genereren(doel, incidenten=[])
        self.assertEqual(uit["status"], "leeg")
        self.assertTrue(doel.is_file())

    # -- 2619 handmatige storingsnotitie -------------------------------------

    def test_2619_legt_een_handmatige_notitie_vast(self):
        uit = incidenten.handmatige_storingsnotitie("koffer-01", "vreemd geluid bij de schijf",
                                                    register_pad=self.register)
        self.assertEqual(uit["status"], "vastgelegd")
        register = _lees_register(self.register)
        self.assertEqual(register["incidenten"][0]["bron"], "handmatig")
        self.assertEqual(register["incidenten"][0]["machine"], "koffer-01")

    def test_2619_weigert_een_lege_notitie(self):
        uit = incidenten.handmatige_storingsnotitie("koffer-01", "  ", register_pad=self.register)
        self.assertEqual(uit["status"], "geweigerd")

    # -- 2620 storingshistorie per machine -----------------------------------

    def test_2620_telt_de_storingen_per_machine(self):
        uit = incidenten.storingshistorie_per_machine([
            _incident(1, machine="koffer-01", soort="schijf"),
            _incident(2, machine="koffer-01", soort="schijf"),
            _incident(3, machine="koffer-02", soort="netwerk"),
        ])
        self.assertEqual(uit["per_machine"]["koffer-01"]["aantal"], 2)
        self.assertEqual(uit["meeste"], "koffer-01")
        self.assertEqual(uit["per_machine"]["koffer-01"]["soorten"]["schijf"], 2)

    def test_2620_zonder_incidenten_is_de_historie_leeg(self):
        uit = incidenten.storingshistorie_per_machine([])
        self.assertEqual(uit["status"], "leeg")

    # -- de module zelf ------------------------------------------------------

    def test_alle_twintig_opties_staan_er(self):
        self.assertEqual(len(incidenten.OPTIES), 20)
        self.assertEqual([o[0] for o in incidenten.OPTIES], list(range(2601, 2621)))

    def test_elke_optiefunctie_bestaat(self):
        for nummer, _titel, functie in incidenten.OPTIES:
            with self.subTest(optie=nummer):
                self.assertTrue(callable(getattr(incidenten, functie, None)))

    def test_elke_uitkomst_heeft_nummer_status_bewijs_en_reden(self):
        uit = incidenten.foutcode_bij_inname("E-LEES")
        for sleutel in ("nummer", "status", "bewijs", "reden"):
            self.assertIn(sleutel, uit)
        self.assertIsInstance(uit["bewijs"], list)

    def test_nog_na_te_gaan_heeft_altijd_een_onderwerp_en_reden(self):
        self.assertTrue(incidenten.NOG_NA_TE_GAAN)
        for punt in incidenten.NOG_NA_TE_GAAN:
            self.assertTrue(punt["onderwerp"])
            self.assertTrue(punt["reden"])


if __name__ == "__main__":
    unittest.main()
