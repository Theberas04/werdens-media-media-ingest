"""Tests voor groep L (500-boek 221-240): tijd, planning en vensters."""
from __future__ import annotations

import tempfile
import unittest
from datetime import date, datetime, timedelta, timezone
from pathlib import Path

from applicatie import vensters
from applicatie.vensters import Venster


class VensterTest(unittest.TestCase):
    def test_gewone_dag_binnen_en_buiten(self) -> None:
        v = Venster("kantoor", "09:00", "17:00")
        self.assertTrue(v.bevat(datetime(2026, 12, 14, 10, 0)))   # maandag
        self.assertFalse(v.bevat(datetime(2026, 12, 14, 8, 59)))
        self.assertFalse(v.bevat(datetime(2026, 12, 14, 17, 0)))

    def test_venster_over_middernacht(self) -> None:
        v = Venster("nacht", "23:00", "06:00", dagen=(0,))
        self.assertTrue(v.bevat(datetime(2026, 12, 14, 23, 30)))  # maandagavond hoort erbij
        self.assertTrue(v.bevat(datetime(2026, 12, 15, 5, 0)))    # dinsdagnacht nog wel
        self.assertFalse(v.bevat(datetime(2026, 12, 15, 6, 0)))
        self.assertFalse(v.bevat(datetime(2026, 12, 15, 23, 30)))  # dinsdagavond niet

    def test_weekendvenster_alleen_in_het_weekend(self) -> None:
        self.assertTrue(vensters.in_venster("weekendvenster", datetime(2026, 12, 19, 14, 0)))
        self.assertFalse(vensters.in_venster("weekendvenster", datetime(2026, 12, 18, 14, 0)))

    def test_onbekend_venster_weigert(self) -> None:
        with self.assertRaises(ValueError):
            vensters.in_venster("vrijdagmiddagvenster", datetime(2026, 12, 18, 14, 0))

    def test_eerstvolgend_moment_vindt_de_nacht(self) -> None:
        v = Venster("nacht", "00:00", "06:00")
        gevonden = vensters.eerstvolgend_moment(v, datetime(2026, 12, 14, 22, 30))
        self.assertEqual(gevonden, datetime(2026, 12, 15, 0, 0))

    def test_eerstvolgend_moment_geeft_nu_terug_als_het_open_is(self) -> None:
        v = Venster("nacht", "00:00", "06:00")
        nu = datetime(2026, 12, 15, 3, 0)
        self.assertEqual(vensters.eerstvolgend_moment(v, nu), nu)


class StilteTest(unittest.TestCase):
    def test_meldingen_alleen_op_werkuren(self) -> None:
        stilte = vensters.Stilte(van="08:00", tot="20:00")
        self.assertTrue(stilte.toegestaan(datetime(2026, 12, 14, 12, 0)))
        self.assertFalse(stilte.toegestaan(datetime(2026, 12, 14, 23, 0)))

    def test_meldingsstilte_zet_de_meldingen_een_uur_uit(self) -> None:
        stilte = vensters.Stilte()
        nu = datetime(2026, 12, 14, 12, 0)
        eind = stilte.stil_tot(nu)
        self.assertEqual(eind, datetime(2026, 12, 14, 13, 0))
        self.assertFalse(stilte.toegestaan(nu))
        with self.assertRaises(ValueError):
            stilte.stil_tot(nu)  # al uit


class PlanningTest(unittest.TestCase):
    def setUp(self) -> None:
        self.planning = [
            {"datum": "2026-12-14", "productie": "Bruiloft Van Dijk", "kaarten": ["CAM-A-001"],
             "operator": "Tom", "klant": "Van Dijk", "bestemming": "Bruidsfotografie"},
            {"datum": "2026-12-14", "productie": "Bedrijfsfilm", "kaarten": ["CAM-B-002"],
             "operator": "Sanne", "klant": "Kern BV", "bestemming": ""},
            {"datum": "2026-12-16", "productie": "Documentaire", "kaarten": ["CAM-C-003", "CAM-C-004"],
             "operator": "Tom", "klant": "NOS", "bestemming": ""},
        ]

    def test_draaidagplanning_met_afvinklijst(self) -> None:
        uit = vensters.draaidagplanning(self.planning, "2026-12-14", afgevinkt={"CAM-A-001"})
        self.assertEqual(uit["aantal"], 2)
        self.assertEqual(uit["open"], ["CAM-B-002"])
        self.assertFalse(uit["klaar"])
        uit2 = vensters.draaidagplanning(self.planning, "2026-12-14",
                                         afgevinkt={"CAM-A-001", "CAM-B-002"})
        self.assertTrue(uit2["klaar"])

    def test_weekplanning_loopt_van_maandag_tot_zondag(self) -> None:
        uit = vensters.weekplanning(self.planning, vanaf="2026-12-14")
        self.assertEqual(uit["vanaf"], "2026-12-14")
        self.assertEqual(len(uit["dagen"]), 7)
        self.assertEqual(uit["dagen"][0]["dag"], "maandag")
        self.assertEqual(uit["kaarten"], 4)

    def test_maandplanning_toont_alleen_draaidagen(self) -> None:
        uit = vensters.maandplanning(self.planning, jaar=2026, maand=12)
        self.assertEqual(uit["draaidagen"], 2)
        self.assertEqual(uit["kaarten"], 4)

    def test_maandplanning_weigert_een_onmogelijke_maand(self) -> None:
        with self.assertRaises(ValueError):
            vensters.maandplanning(self.planning, jaar=2026, maand=13)

    def test_export_en_import_gaan_rond(self) -> None:
        map_ = Path(tempfile.mkdtemp())
        uit = vensters.exporteer_planning(self.planning, map_ / "planning.csv")
        self.assertEqual(uit["regels"], 3)
        terug = vensters.importeer_planning(map_ / "planning.csv")
        self.assertEqual(terug["aantal"], 3)
        op_datum = {r["productie"]: r["kaarten"] for r in terug["regels"]}
        self.assertEqual(op_datum["Bruiloft Van Dijk"], ["CAM-A-001"])
        self.assertEqual(op_datum["Documentaire"], ["CAM-C-003", "CAM-C-004"])

    def test_naar_ics_bevat_een_echte_agenda(self) -> None:
        tekst = vensters.naar_ics(self.planning)
        self.assertTrue(tekst.startswith("BEGIN:VCALENDAR"))
        self.assertTrue(tekst.rstrip().endswith("END:VCALENDAR"))
        self.assertEqual(tekst.count("BEGIN:VEVENT"), 3)
        self.assertIn("SUMMARY:Bruiloft Van Dijk", tekst)
        self.assertIn("kaart: CAM-A-001", tekst)


class KlokTest(unittest.TestCase):
    def test_herinnering_meldt_een_blijvende_taak(self) -> None:
        taken = [{"naam": "CAM-A-001", "begonnen": "2026-12-14T10:00:00", "klaar": False},
                 {"naam": "CAM-B-002", "begonnen": "2026-12-14T11:50:00", "klaar": False}]
        uit = vensters.herinneringen(taken, nu=datetime(2026, 12, 14, 12, 0), drempel_minuten=60)
        self.assertEqual([r["naam"] for r in uit], ["CAM-A-001"])

    def test_deadlinebewaking_ziet_te_laat_en_krap(self) -> None:
        nu = datetime(2026, 12, 14, 12, 0)
        taken = [
            {"naam": "te laat", "deadline": "2026-12-14T11:00:00"},
            {"naam": "krap", "deadline": "2026-12-14T18:00:00",
             "verwacht_klaar": datetime(2026, 12, 14, 19, 0)},
            {"naam": "in orde", "deadline": "2026-12-14T18:00:00",
             "verwacht_klaar": datetime(2026, 12, 14, 13, 0)},
        ]
        uit = vensters.deadline_bewaking(taken, nu=nu)
        self.assertEqual([t["naam"] for t in uit["te_laat"]], ["te laat"])
        self.assertEqual([t["naam"] for t in uit["krap"]], ["krap"])
        self.assertFalse(uit["in_orde"])

    def test_aftellen_telt_naar_beneden_en_meldt_te_laat(self) -> None:
        uit = vensters.aftellen("2026-12-15T12:30:00", nu=datetime(2026, 12, 14, 12, 0))
        self.assertEqual((uit["dagen"], uit["uren"], uit["minuten"]), (1, 0, 30))
        self.assertFalse(uit["verstreken"])
        laat = vensters.aftellen("2026-12-14T11:00:00", nu=datetime(2026, 12, 14, 12, 0))
        self.assertTrue(laat["verstreken"])

    def test_verwachte_duur_rekent_met_de_doorvoer(self) -> None:
        uit = vensters.verwachte_duur(1024 * 1024 * 100, 100.0)
        self.assertAlmostEqual(uit["seconden"], 1.0, places=3)
        with self.assertRaises(ValueError):
            vensters.verwachte_duur(1024, 0)

    def test_geschatte_wachttijd_op_grond_van_de_eerste_bestanden(self) -> None:
        uit = vensters.geschatte_wachttijd(gedaan=10, totaal=30, verstreken_seconden=30)
        self.assertAlmostEqual(uit["resterend_seconden"], 60.0, places=3)
        self.assertIn("klaar", uit["tekst"])
        leeg = vensters.geschatte_wachttijd(gedaan=0, totaal=30, verstreken_seconden=0)
        self.assertIn("geen schatting", leeg["tekst"])
        klaar = vensters.geschatte_wachttijd(gedaan=30, totaal=30, verstreken_seconden=90)
        self.assertTrue(klaar["klaar"])


class OnderbrekenTest(unittest.TestCase):
    def test_pauzeren_en_hervatten_behoudt_de_tussenstand(self) -> None:
        stand = {"gedaan": 12, "totaal": 30, "klaar": ["a.mov"]}
        gepauzeerd = vensters.pauzeren(stand, nu=datetime(2026, 12, 14, 12, 0))
        self.assertTrue(gepauzeerd["gepauzeerd"])
        self.assertEqual(gepauzeerd["hervat_vanaf"], 12)
        hervat = vensters.hervatten(gepauzeerd, nu=datetime(2026, 12, 14, 12, 5))
        self.assertFalse(hervat["gepauzeerd"])
        self.assertEqual(hervat["pauze_seconden"], 300)
        self.assertEqual(hervat["gedaan"], 12)

    def test_pauzeren_twee_keer_weigert(self) -> None:
        stand = vensters.pauzeren({"gedaan": 1}, nu=datetime(2026, 12, 14, 12, 0))
        with self.assertRaises(ValueError):
            vensters.pauzeren(stand, nu=datetime(2026, 12, 14, 12, 1))

    def test_herstartbeleid_loopt_op_en_stopt_op_het_maximum(self) -> None:
        self.assertEqual(vensters.herstart_beleid(0)["wachttijd_seconden"], 5.0)
        self.assertEqual(vensters.herstart_beleid(1)["wachttijd_seconden"], 10.0)
        self.assertFalse(vensters.herstart_beleid(3, maximum=3)["opnieuw"])
        self.assertIn("iemand nodig", vensters.herstart_beleid(3, maximum=3)["tekst"])


class FeestdagenTest(unittest.TestCase):
    def test_pasen_klopt_met_de_werkelijke_datums(self) -> None:
        self.assertEqual(vensters.feestdagen(2026)["Eerste paasdag"], "2026-04-05")
        self.assertEqual(vensters.feestdagen(2025)["Eerste paasdag"], "2025-04-20")
        self.assertEqual(vensters.feestdagen(2024)["Eerste paasdag"], "2024-03-31")

    def test_koningsdag_wijkt_uit_naar_zaterdag_als_de_27e_een_zondag_is(self) -> None:
        self.assertEqual(vensters.feestdagen(2025)["Koningsdag"], "2025-04-26")  # 27-4-2025 = zondag
        self.assertEqual(vensters.feestdagen(2026)["Koningsdag"], "2026-04-27")

    def test_hemelvaart_en_pinksteren_volgen_pasen(self) -> None:
        uit = vensters.feestdagen(2026)
        self.assertEqual(uit["Hemelvaartsdag"], "2026-05-14")
        self.assertEqual(uit["Eerste pinksterdag"], "2026-05-24")

    def test_werkmoment_laat_weekend_en_feestdagen_vallen(self) -> None:
        self.assertTrue(vensters.is_werkmoment(datetime(2026, 12, 14, 10, 0)))   # maandag
        self.assertFalse(vensters.is_werkmoment(datetime(2026, 12, 19, 10, 0)))  # zaterdag
        self.assertFalse(vensters.is_werkmoment(datetime(2026, 12, 25, 10, 0)))  # kerst


class ZomertijdTest(unittest.TestCase):
    def test_wintertijd_is_utc_plus_een(self) -> None:
        self.assertEqual(vensters.naar_utc(datetime(2026, 1, 15, 12, 0)),
                         datetime(2026, 1, 15, 11, 0, tzinfo=timezone.utc))
        self.assertFalse(vensters.is_zomertijd(datetime(2026, 1, 15, 12, 0)))

    def test_zomertijd_is_utc_plus_twee(self) -> None:
        self.assertEqual(vensters.naar_utc(datetime(2026, 6, 15, 12, 0)),
                         datetime(2026, 6, 15, 10, 0, tzinfo=timezone.utc))
        self.assertTrue(vensters.is_zomertijd(datetime(2026, 6, 15, 12, 0)))

    def test_de_overgang_in_maart_valt_echt_op_de_laatste_zondag(self) -> None:
        # zomertijd begint op de laatste zondag van maart (02:00 -> 03:00)
        self.assertFalse(vensters.is_zomertijd(datetime(2026, 3, 29, 1, 30)))
        self.assertTrue(vensters.is_zomertijd(datetime(2026, 3, 29, 3, 30)))
        # en eindigt op de laatste zondag van oktober (03:00 -> 02:00)
        self.assertTrue(vensters.is_zomertijd(datetime(2026, 10, 25, 1, 30)))
        self.assertFalse(vensters.is_zomertijd(datetime(2026, 10, 25, 3, 30)))


class ZomertijdTerugvalTest(unittest.TestCase):
    """De EU-regel die geldt als de tijdzonebestanden ontbreken (Windows zonder tzdata)."""

    def setUp(self) -> None:
        self.zone = vensters._EuZomertijd()

    def test_dezelfde_overgangen_als_de_echte_tijdzone(self) -> None:
        for moment, verwacht in ((datetime(2026, 1, 15, 12, 0), False),
                                 (datetime(2026, 6, 15, 12, 0), True),
                                 (datetime(2026, 3, 29, 1, 30), False),
                                 (datetime(2026, 3, 29, 3, 30), True),
                                 (datetime(2026, 10, 25, 1, 30), True),
                                 (datetime(2026, 10, 25, 3, 30), False),
                                 (datetime(2026, 12, 14, 12, 0), False)):
            with self.subTest(moment=moment):
                self.assertEqual(bool(self.zone.dst(moment)), verwacht)

    def test_het_verschil_is_een_of_twee_uur(self) -> None:
        self.assertEqual(self.zone.utcoffset(datetime(2026, 1, 15, 12, 0)), timedelta(hours=1))
        self.assertEqual(self.zone.utcoffset(datetime(2026, 6, 15, 12, 0)), timedelta(hours=2))
        self.assertEqual(self.zone.tzname(datetime(2026, 1, 15, 12, 0)), "CET")
        self.assertEqual(self.zone.tzname(datetime(2026, 6, 15, 12, 0)), "CEST")

    def test_naar_utc_werkt_ook_met_de_terugval(self) -> None:
        bewaard, vensters.AMSTERDAM = vensters.AMSTERDAM, self.zone
        try:
            self.assertEqual(vensters.naar_utc(datetime(2026, 6, 15, 12, 0)),
                             datetime(2026, 6, 15, 10, 0, tzinfo=timezone.utc))
            self.assertTrue(vensters.is_zomertijd(datetime(2026, 6, 15, 12, 0)))
        finally:
            vensters.AMSTERDAM = bewaard


class BeschrijvingTest(unittest.TestCase):
    def test_beschrijf_noemt_de_vensters_en_een_feestdag(self) -> None:
        tekst = vensters.beschrijf()
        self.assertIn("nachtvenster", tekst)
        self.assertIn("Nieuwjaarsdag", tekst)


if __name__ == "__main__":
    unittest.main()