"""Tests voor groep EB (zesde optieboek 2581-2600): dag- en weekrapportage.

Elke optie wordt tegen echte tijdelijke gegevens getoetst: een geschiedenis met
echte innames, opleveringen met klant en moment, en een schijf die echt wordt
gemeten. Eerst het geval waarin de gegevens er zijn, daarna het geval waarin ze
ontbreken — dan moet de functie eerlijk "niet vast te stellen" of "leeg" zeggen
in plaats van een getal of naam te verzinnen.

De geschiedenis wordt met :func:`applicatie.history.bewaar_ingest` opgebouwd,
dezelfde functie die de app zelf gebruikt, zodat de tests niet langs de echte
opslagvorm heen werken.
"""
from __future__ import annotations

import json
import tempfile
import unittest
from datetime import datetime, timedelta, timezone
from pathlib import Path

from applicatie import dagrapportage, history


def _vandaag(dagen: int = 0) -> str:
    """Een ISO-datum, eventueel een aantal dagen terug."""
    return (datetime.now(timezone.utc) + timedelta(days=dagen)).date().isoformat()


def _oplevering(klant: str, dag: str, *, kaart: str = "K1", productie: str = "Serie X",
                bestanden: int = 2, bytes_: int = 1000, mislukt: int = 0,
                overgeslagen: int = 0) -> dict:
    """Eén oplevering in de vorm die klant.rapportage.totalen verwacht."""
    return {"map": f"/mnt/{kaart}", "klant": klant, "productie": productie, "kaart": kaart,
            "moment": datetime.fromisoformat(dag).replace(tzinfo=timezone.utc),
            "bestanden": bestanden, "bytes": bytes_, "overgeslagen": overgeslagen,
            "mislukt": mislukt}


class DagrapportageTest(unittest.TestCase):
    def setUp(self) -> None:
        self.map = Path(tempfile.mkdtemp())
        self.gegevens = self.map / "ingest-history.jsonl"

    def _vul_geschiedenis(self, dag: str | None = None, **extra) -> None:
        dag = dag or _vandaag()
        resultaat = {"status": extra.get("status", "verified"),
                     "file_count": extra.get("file_count", 3),
                     "bytes": extra.get("bytes", 3000),
                     "manifest": {"created_utc": f"{dag}T10:00:00",
                                  "card_id": extra.get("kaart", "C1"),
                                  "shoot": extra.get("shoot", "Serie X")}}
        history.bewaar_ingest(resultaat, self.gegevens)

    # -- 2581 dagrapport van de ingest -------------------------------------

    def test_2581_maakt_een_dagrapport_van_de_innames(self):
        self._vul_geschiedenis()
        uit = dagrapportage.dagrapport_van_de_ingest(self.gegevens)
        self.assertEqual(uit["status"], "goed")
        self.assertEqual(uit["innames"], 1)
        self.assertEqual(uit["bestanden"], 3)
        self.assertEqual(uit["bytes"], 3000)
        self.assertIn("Dagrapport", uit["tekst"])

    def test_2581_zonder_innames_is_het_rapport_leeg(self):
        uit = dagrapportage.dagrapport_van_de_ingest(self.gegevens, datum="2001-01-01")
        self.assertEqual(uit["status"], "leeg")
        self.assertEqual(uit["innames"], 0)

    # -- 2582 weekoverzicht per klant --------------------------------------

    def test_2582_groepeert_per_klant_met_draaidagen(self):
        dag = _vandaag()
        opleveringen = [_oplevering("Acme", dag, kaart="K1"),
                        _oplevering("Acme", dag, kaart="K2"),
                        _oplevering("Beta", dag, kaart="K3")]
        uit = dagrapportage.weekoverzicht_per_klant(opleveringen, vanaf=dag)
        self.assertEqual(uit["status"], "goed")
        per_klant = {k["klant"]: k for k in uit["klanten"]}
        self.assertEqual(per_klant["Acme"]["opleveringen"], 2)
        self.assertEqual(per_klant["Beta"]["opleveringen"], 1)
        self.assertEqual(per_klant["Acme"]["draaidagen"], 1)

    def test_2582_zonder_opleveringen_in_de_week_is_leeg(self):
        uit = dagrapportage.weekoverzicht_per_klant([], vanaf="2001-01-01")
        self.assertEqual(uit["status"], "leeg")

    # -- 2583 maandrapport opstellen ---------------------------------------

    def test_2583_maakt_een_maandrapport(self):
        self._vul_geschiedenis()
        maand = _vandaag()[:7]
        uit = dagrapportage.maandrapport_opstellen(self.gegevens, maand=maand)
        self.assertEqual(uit["status"], "goed")
        self.assertEqual(uit["innames"], 1)
        self.assertIn(maand, uit["tekst"])

    def test_2583_weigert_een_onzinnige_maand(self):
        with self.assertRaises(dagrapportage.DagrapportageError):
            dagrapportage.maandrapport_opstellen(self.gegevens, maand="december")

    # -- 2584 rapporttijdstip per draaidag ---------------------------------

    def test_2584_stelt_de_rapporttijd_in_en_leest_hem_terug(self):
        beleid = self.map / "rapporttijd.json"
        uit = dagrapportage.rapporttijdstip_instellen("Serie X", "22:30", beleid_pad=beleid)
        self.assertEqual(uit["status"], "ingesteld")
        self.assertEqual(uit["tijd"], "22:30")
        self.assertEqual(dagrapportage.rapporttijdstip_voor("Serie X", beleid_pad=beleid), "22:30")

    def test_2584_weigert_een_ongeldige_tijd(self):
        beleid = self.map / "rapporttijd.json"
        uit = dagrapportage.rapporttijdstip_instellen("Serie X", "25:99", beleid_pad=beleid)
        self.assertEqual(uit["status"], "geweigerd")
        self.assertFalse(beleid.is_file())
        self.assertEqual(dagrapportage.rapporttijdstip_voor("Serie X", beleid_pad=beleid),
                         dagrapportage.STANDAARD_RAPPORTTIJD)

    # -- 2585 export van het dagrapport ------------------------------------

    def test_2585_exporteert_naar_markdown_en_json(self):
        self._vul_geschiedenis()
        rapport = dagrapportage.dagrapport_van_de_ingest(self.gegevens)
        md = dagrapportage.exporteer_dagrapport(rapport, self.map / "rap.md")
        self.assertEqual(md["status"], "goed")
        self.assertTrue((self.map / "rap.md").is_file())
        js = dagrapportage.exporteer_dagrapport(rapport, self.map / "rap.json", formaat="json")
        self.assertEqual(js["status"], "goed")
        self.assertIn("nummer", (self.map / "rap.json").read_text(encoding="utf-8"))

    def test_2585_weigert_een_leeg_rapport(self):
        uit = dagrapportage.exporteer_dagrapport({}, self.map / "leeg.md")
        self.assertEqual(uit["status"], "geweigerd")

    # -- 2586 rapportage per operator --------------------------------------

    def test_2586_telt_per_operator(self):
        uit = dagrapportage.rapportage_per_operator(
            [{"operator": "Sanne", "bytes": 500, "bestanden": 2},
             {"operator": "Sanne", "bytes": 300},
             {"operator": "Tim", "bytes": 100}])
        self.assertEqual(uit["status"], "goed")
        per = {o["operator"]: o for o in uit["operators"]}
        self.assertEqual(per["Sanne"]["innames"], 2)
        self.assertEqual(per["Sanne"]["bytes"], 800)

    def test_2586_zonder_operator_is_niet_vast_te_stellen(self):
        uit = dagrapportage.rapportage_per_operator([{"bytes": 100}])
        self.assertEqual(uit["status"], "niet vast te stellen")

    # -- 2587 urenoverzicht per productie ----------------------------------

    def test_2587_telt_uren_per_productie(self):
        uit = dagrapportage.urenoverzicht_per_productie(
            [{"productie": "Serie X", "uren": 4},
             {"productie": "Serie X", "van": "2026-12-17T09:00:00", "tot": "2026-12-17T11:00:00"},
             {"productie": "Serie Y", "uren": 3}])
        self.assertEqual(uit["status"], "goed")
        per = {p["productie"]: p["uren"] for p in uit["producties"]}
        self.assertEqual(per["Serie X"], 6.0)
        self.assertEqual(uit["totaal_uren"], 9.0)

    def test_2587_zonder_uren_is_niet_vast_te_stellen(self):
        uit = dagrapportage.urenoverzicht_per_productie([{"productie": "Serie X"}])
        self.assertEqual(uit["status"], "niet vast te stellen")

    # -- 2588 productievoortgang in cijfers --------------------------------

    def test_2588_rekent_de_voortgang_uit(self):
        uit = dagrapportage.productievoortgang_in_cijfers(
            "Serie X", fasen=[{"naam": "Inname", "klaar": 10, "totaal": 10},
                              {"naam": "Montage", "klaar": 5, "totaal": 10}])
        self.assertEqual(uit["status"], "goed")
        self.assertEqual(uit["percentage"], 75.0)

    def test_2588_zonder_fasen_is_niet_vast_te_stellen(self):
        uit = dagrapportage.productievoortgang_in_cijfers("Serie X")
        self.assertEqual(uit["status"], "niet vast te stellen")

    # -- 2589 bestandsstatistieken per dag ---------------------------------

    def test_2589_telt_bestanden_per_dag_en_formaat(self):
        uit = dagrapportage.bestandsstatistieken_per_dag(
            [{"moment": "2026-12-17T10:00:00", "bytes": 100, "extensie": "MOV"},
             {"moment": "2026-12-17T11:00:00", "bytes": 200, "extensie": "MOV"},
             {"moment": "2026-12-18T09:00:00", "bytes": 50, "extensie": "WAV"}])
        self.assertEqual(uit["status"], "goed")
        per = {d["datum"]: d for d in uit["dagen"]}
        self.assertEqual(per["2026-12-17"]["bestanden"], 2)
        self.assertEqual(per["2026-12-17"]["formaten"], {"mov": 2})

    def test_2589_zonder_gegevens_is_leeg(self):
        uit = dagrapportage.bestandsstatistieken_per_dag([])
        self.assertEqual(uit["status"], "leeg")

    # -- 2590 foutstatistieken per week ------------------------------------

    def test_2590_telt_fouten_per_week(self):
        uit = dagrapportage.foutstatistieken_per_week(
            [{"moment": "2026-12-17T10:00:00", "niveau": "fout", "soort": "leesfout"},
             {"moment": "2026-12-17T11:00:00", "niveau": "waarschuwing", "soort": "traag"},
             {"moment": "2026-12-18T09:00:00", "niveau": "fout"}])
        self.assertEqual(uit["status"], "goed")
        self.assertEqual(len(uit["weken"]), 1)
        self.assertEqual(uit["weken"][0]["fouten"], 2)
        self.assertEqual(uit["weken"][0]["waarschuwingen"], 1)

    def test_2590_zonder_gegevens_is_leeg(self):
        uit = dagrapportage.foutstatistieken_per_week([])
        self.assertEqual(uit["status"], "leeg")

    # -- 2591 snelheidsrapport per schijf ----------------------------------

    def test_2591_vat_metingen_per_schijf_samen(self):
        uit = dagrapportage.snelheidsrapport_per_schijf(
            [{"schijf": "ssd-a", "mbps": 450}, {"schijf": "ssd-a", "mbps": 350},
             {"schijf": "ssd-b", "mbps": 80}], paden=[self.map])
        self.assertEqual(uit["status"], "goed")
        per = {s["schijf"]: s for s in uit["schijven"]}
        self.assertEqual(per["ssd-a"]["gemiddeld_mbps"], 400.0)
        self.assertEqual(per["ssd-a"]["metingen"], 2)
        self.assertIn("ssd-b", uit["traag"])

    def test_2591_zonder_metingen_is_niet_vast_te_stellen(self):
        uit = dagrapportage.snelheidsrapport_per_schijf([])
        self.assertEqual(uit["status"], "niet vast te stellen")

    # -- 2592 rapportage naar de leiding -----------------------------------

    def test_2592_vat_de_levering_samen(self):
        opleveringen = [_oplevering("Acme", _vandaag()), _oplevering("Beta", _vandaag(), mislukt=1)]
        uit = dagrapportage.rapportage_naar_de_leiding(opleveringen)
        self.assertEqual(uit["status"], "goed")
        self.assertEqual(uit["cijfers"]["opleveringen"], 2)
        self.assertIn("Overzicht voor de leiding", uit["tekst"])

    def test_2592_uit_de_geschiedenis_zonder_opleveringen(self):
        self._vul_geschiedenis()
        uit = dagrapportage.rapportage_naar_de_leiding(geschiedenis_pad=self.gegevens)
        self.assertEqual(uit["status"], "goed")
        self.assertIn("geschiedenis", uit["reden"])

    # -- 2593 grafiek van de week ------------------------------------------

    def test_2593_maakt_een_tekstgrafiek(self):
        uit = dagrapportage.grafiek_van_de_week({"2026-12-16": 100, "2026-12-17": 300})
        self.assertEqual(uit["status"], "goed")
        self.assertIn("#", uit["grafiek"])
        self.assertIn("2026-12-17", uit["grafiek"])

    def test_2593_zonder_dagen_is_leeg(self):
        uit = dagrapportage.grafiek_van_de_week({})
        self.assertEqual(uit["status"], "leeg")

    # -- 2594 automatisch dagverslag ---------------------------------------

    def test_2594_stelt_een_dagverslag_op(self):
        self._vul_geschiedenis()
        uit = dagrapportage.automatisch_dagverslag(self.gegevens)
        self.assertEqual(uit["status"], "goed")
        self.assertIn("1 inname", uit["verslag"])

    def test_2594_zonder_innames_is_leeg(self):
        uit = dagrapportage.automatisch_dagverslag(self.gegevens, datum="2001-01-01")
        self.assertEqual(uit["status"], "leeg")
        self.assertEqual(uit["verslag"], "")

    # -- 2595 verslag per team ---------------------------------------------

    def test_2595_groepeert_per_team(self):
        uit = dagrapportage.verslag_per_team(
            [{"team": "Set A", "bytes": 100}, {"team": "Set A", "bytes": 200},
             {"team": "Set B", "bytes": 50}], teams=["Set C"])
        self.assertEqual(uit["status"], "goed")
        per = {t["team"]: t for t in uit["teams"]}
        self.assertEqual(per["Set A"]["bytes"], 300)
        self.assertEqual(per["Set C"]["bytes"], 0)

    def test_2595_zonder_team_is_niet_vast_te_stellen(self):
        uit = dagrapportage.verslag_per_team([{"bytes": 100}])
        self.assertEqual(uit["status"], "niet vast te stellen")

    # -- 2596 verzamelrapport per maand ------------------------------------

    def test_2596_bundelt_per_afdeling(self):
        uit = dagrapportage.verzamelrapport_per_maand(
            [{"afdeling": "Inname", "innames": 2, "bytes": 1000},
             {"afdeling": "Inname", "innames": 1, "bytes": 500},
             {"afdeling": "Montage", "innames": 1, "bytes": 200}], maand="2026-12")
        self.assertEqual(uit["status"], "goed")
        per = {a["afdeling"]: a for a in uit["afdelingen"]}
        self.assertEqual(per["Inname"]["innames"], 3)
        self.assertEqual(per["Inname"]["bytes"], 1500)

    def test_2596_zonder_afdeling_is_niet_vast_te_stellen(self):
        uit = dagrapportage.verzamelrapport_per_maand([{"innames": 1}])
        self.assertEqual(uit["status"], "niet vast te stellen")

    # -- 2597 klantvriendelijk weekrapport ---------------------------------

    def test_2597_maakt_een_rapport_voor_de_klant(self):
        dag = _vandaag()
        opleveringen = [_oplevering("Acme", dag, kaart="K1"),
                        _oplevering("Beta", dag, kaart="K2")]
        uit = dagrapportage.klantvriendelijk_weekrapport("Acme", opleveringen, vanaf=dag)
        self.assertEqual(uit["status"], "goed")
        self.assertEqual(uit["klant"], "Acme")
        self.assertIn("Beste Acme", uit["tekst"])
        self.assertNotIn("Beta", uit["tekst"])

    def test_2597_zonder_levering_aan_deze_klant_is_leeg(self):
        uit = dagrapportage.klantvriendelijk_weekrapport("Acme", [], vanaf=_vandaag())
        self.assertEqual(uit["status"], "leeg")

    # -- 2598 rapportage op vaste tijden -----------------------------------

    def test_2598_neemt_vaste_tijden_op_en_bepaalt_de_volgende(self):
        beleid = self.map / "tijden.json"
        nu = datetime(2026, 12, 17, 12, 0, tzinfo=timezone.utc)
        uit = dagrapportage.rapportage_op_vaste_tijden(["18:00", "06:30"], beleid_pad=beleid,
                                                       nu=nu)
        self.assertEqual(uit["status"], "ingesteld")
        self.assertEqual(uit["tijden"], ["06:30", "18:00"])
        self.assertTrue(uit["eerstvolgende"].startswith("18:00"))
        self.assertTrue(beleid.is_file())

    def test_2598_weigert_een_ongeldige_tijd(self):
        uit = dagrapportage.rapportage_op_vaste_tijden(["08:00", "kwart voor negen"])
        self.assertEqual(uit["status"], "geweigerd")

    # -- 2599 vergelijk dag met dag ----------------------------------------

    def test_2599_vergelijkt_twee_dagen(self):
        uit = dagrapportage.vergelijk_dag_met_dag(
            {"datum": "2026-12-16", "innames": 2, "bestanden": 10, "bytes": 1000},
            {"datum": "2026-12-17", "innames": 2, "bestanden": 12, "bytes": 1000})
        self.assertEqual(uit["status"], "afwijking")
        per = {v["veld"]: v for v in uit["verschillen"]}
        self.assertEqual(per["bestanden"]["verschil"], 2)

    def test_2599_gelijke_dagen_zijn_goed(self):
        dag = {"datum": "2026-12-17", "innames": 1, "bestanden": 5, "bytes": 500}
        uit = dagrapportage.vergelijk_dag_met_dag(dag, dict(dag))
        self.assertEqual(uit["status"], "goed")
        self.assertEqual(uit["reden"], "")

    # -- 2600 jaaroverzicht van opdrachten ---------------------------------

    def test_2600_groepeert_per_opdracht(self):
        dag = _vandaag()
        opleveringen = [_oplevering("Acme", dag, productie="Klus A"),
                        _oplevering("Acme", dag, productie="Klus B")]
        uit = dagrapportage.jaaroverzicht_van_opdrachten(opleveringen, jaar=dag[:4])
        self.assertEqual(uit["status"], "goed")
        self.assertEqual(len(uit["opdrachten"]), 2)

    def test_2600_zonder_opleveringen_is_leeg(self):
        uit = dagrapportage.jaaroverzicht_van_opdrachten([], jaar="2001")
        self.assertEqual(uit["status"], "leeg")

    # -- de module zelf ----------------------------------------------------

    def test_alle_twintig_opties_staan_er(self):
        self.assertEqual(len(dagrapportage.OPTIES), 20)
        self.assertEqual([o[0] for o in dagrapportage.OPTIES], list(range(2581, 2601)))

    def test_elke_optiefunctie_bestaat_en_heeft_een_docstring(self):
        for nummer, titel, functienaam in dagrapportage.OPTIES:
            functie = getattr(dagrapportage, functienaam, None)
            self.assertTrue(callable(functie), functienaam)
            self.assertTrue((functie.__doc__ or "").strip().startswith(f"{nummer} —"),
                            f"docstring van {functienaam} begint niet met het nummer")

    def test_elke_uitkomst_heeft_status_bewijs_en_reden(self):
        uit = dagrapportage.grafiek_van_de_week({"2026-12-17": 10})
        for sleutel in ("nummer", "status", "bewijs", "reden"):
            self.assertIn(sleutel, uit)
        self.assertIsInstance(uit["bewijs"], list)

    def test_nog_na_te_gaan_heeft_altijd_een_onderwerp_en_reden(self):
        self.assertTrue(dagrapportage.NOG_NA_TE_GAAN)
        for punt in dagrapportage.NOG_NA_TE_GAAN:
            self.assertTrue(punt["onderwerp"])
            self.assertTrue(punt["waarom"])

    def test_een_uitkomst_is_json_weer_te_lezen(self):
        # Bewaakt dat een uitkomst geen onleesbare waarden bevat; met json.dumps en niet met
        # een met de hand geschreven regel, zodat een pad met backslash geen stuurteken wordt.
        self._vul_geschiedenis()
        uit = dagrapportage.dagrapport_van_de_ingest(self.gegevens)
        rond = json.loads(json.dumps(uit, default=str, ensure_ascii=False))
        self.assertEqual(rond["nummer"], 2581)


if __name__ == "__main__":
    unittest.main()
