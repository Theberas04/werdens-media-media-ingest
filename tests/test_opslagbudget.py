"""Tests voor groep DM (zesde boek 2281-2300): opslagbudget en prognose.

Per optie één test die de uitkomst van de echte functie narekent, plus een paar tests op de
gevallen waarin er te weinig gegevens zijn om te rekenen (dan moet de functie dat met de reden
melden in plaats van een getal te gokken).

Proefgegevens worden met :func:`json.dumps` geschreven, nooit met een tekst waarin een pad
staat: op Windows is een backslash in JSON een stuurteken en dan leest de functie niets.
"""
from __future__ import annotations

import json
import tempfile
import unittest
from pathlib import Path

from opslag import opslagbudget
from opslag.opslagbudget import TB, GB


def _schrijf_geschiedenis(pad: Path, regels: list[dict]) -> Path:
    """Schrijf een geschiedenisbestand met echte JSON-regels (veilig op elk systeem)."""
    pad.write_text("\n".join(json.dumps(r, ensure_ascii=False) for r in regels) + "\n",
                   encoding="utf-8")
    return pad


class MetWerkmap(unittest.TestCase):
    """Basis voor testgevallen die een tijdelijke map nodig hebben."""

    def setUp(self) -> None:
        self.basis = Path(tempfile.mkdtemp())


class TabelTest(unittest.TestCase):
    def test_de_twintig_opties_bestaan(self) -> None:
        tabel = opslagbudget.tabel()
        self.assertEqual(len(tabel), 20)
        self.assertEqual([r["nummer"] for r in tabel], list(range(2281, 2301)))
        self.assertTrue(all(r["beschikbaar"] for r in tabel), tabel)

    def test_beschrijf_noemt_alle_nummers(self) -> None:
        tekst = opslagbudget.beschrijf()
        for nummer in range(2281, 2301):
            self.assertIn(str(nummer), tekst)


class BudgetPerProductieTest(MetWerkmap):
    def test_rest_uit_opgegeven_verbruik(self) -> None:
        uit = opslagbudget.budget_per_productie("P001", budget_bytes=10 * GB,
                                                verbruik_bytes=4 * GB)
        self.assertEqual(uit["nummer"], 2281)
        self.assertEqual(uit["status"], "goed")
        self.assertEqual(uit["rest_bytes"], 6 * GB)
        self.assertIn("P001", uit["reden"])

    def test_overschrijding_is_een_afwijking(self) -> None:
        uit = opslagbudget.budget_per_productie("P001", budget_bytes=10 * GB,
                                                verbruik_bytes=12 * GB)
        self.assertEqual(uit["status"], "afwijking")
        self.assertLess(uit["rest_bytes"], 0)

    def test_verbruik_uit_de_geschiedenis(self) -> None:
        pad = _schrijf_geschiedenis(self.basis / "h.jsonl", [
            {"utc": "2026-12-01T10:00:00+00:00", "productie": "P001", "bytes": 3 * GB},
            {"utc": "2026-12-02T10:00:00+00:00", "productie": "P001", "bytes": 2 * GB},
            {"utc": "2026-12-02T11:00:00+00:00", "productie": "P002", "bytes": 9 * GB},
        ])
        uit = opslagbudget.budget_per_productie("P001", budget_bytes=10 * GB,
                                                geschiedenis_pad=pad)
        self.assertEqual(uit["verbruik_bytes"], 5 * GB)

    def test_zonder_verbruik_geen_uitkomst(self) -> None:
        uit = opslagbudget.budget_per_productie("P001", budget_bytes=10 * GB)
        self.assertEqual(uit["status"], "niet vast te stellen")


class PrognoseTest(unittest.TestCase):
    def test_eindgrootte_uit_doorvoer(self) -> None:
        uit = opslagbudget.prognose_op_opnametempo(doorvoer_mbps=100.0, gepland_seconden=3600)
        self.assertEqual(uit["nummer"], 2282)
        self.assertEqual(uit["verwachte_eind_bytes"], int(100.0 * opslagbudget.MIB * 3600))

    def test_zonder_doorvoer_geen_prognose(self) -> None:
        uit = opslagbudget.prognose_op_opnametempo(doorvoer_mbps=0.0, gepland_seconden=3600)
        self.assertEqual(uit["status"], "niet vast te stellen")

    def test_zonder_geplande_duur_geen_prognose(self) -> None:
        uit = opslagbudget.prognose_op_opnametempo(doorvoer_mbps=100.0)
        self.assertEqual(uit["status"], "niet vast te stellen")


class GroeicurveTest(MetWerkmap):
    def test_groei_over_maanden(self) -> None:
        uit = opslagbudget.groeicurve_van_de_opslag(
            maanden={"2026-10": 10 * GB, "2026-11": 12 * GB, "2026-12": 15 * GB})
        self.assertEqual(uit["nummer"], 2283)
        self.assertEqual(uit["status"], "goed")
        self.assertEqual(uit["eerste_bytes"], 10 * GB)
        self.assertEqual(uit["laatste_bytes"], 15 * GB)

    def test_uit_de_geschiedenis(self) -> None:
        pad = _schrijf_geschiedenis(self.basis / "h.jsonl", [
            {"utc": "2026-10-01T00:00:00+00:00", "bytes": GB},
            {"utc": "2026-11-01T00:00:00+00:00", "bytes": 2 * GB},
        ])
        uit = opslagbudget.groeicurve_van_de_opslag(geschiedenis_pad=pad)
        self.assertEqual(uit["laatste_bytes"], 2 * GB)

    def test_te_weinig_maanden(self) -> None:
        uit = opslagbudget.groeicurve_van_de_opslag(maanden={"2026-12": 5 * GB})
        self.assertEqual(uit["status"], "niet vast te stellen")


class DrempelPerSchijfTest(MetWerkmap):
    def test_meetbare_schijf_boven_de_drempel(self) -> None:
        uit = opslagbudget.drempel_per_schijf([self.basis], drempel_procent=1.0)
        self.assertEqual(uit["nummer"], 2284)
        self.assertIn(uit["status"], ("goed", "afwijking"))
        self.assertEqual(uit["aantal_meetbaar"], 1)

    def test_geen_meetbare_schijf(self) -> None:
        uit = opslagbudget.drempel_per_schijf([self.basis / "bestaat-niet"],
                                              drempel_procent=10.0)
        self.assertEqual(uit["status"], "niet vast te stellen")


class PrijsPerTerabyteTest(unittest.TestCase):
    def test_kosten_per_tb_over_jaren(self) -> None:
        uit = opslagbudget.prijs_per_terabyte_opslag(
            dragers=[{"naam": "A", "capaciteit_bytes": TB, "prijs": 100},
                     {"naam": "B", "capaciteit_bytes": TB, "prijs": 100}],
            stroom_per_jaar=50, onderhoud_per_jaar=10, jaren=2)
        self.assertEqual(uit["nummer"], 2285)
        self.assertAlmostEqual(uit["capaciteit_tb"], 2.0)
        self.assertAlmostEqual(uit["kosten_per_tb"], 160.0)

    def test_zonder_dragers_geen_prijs(self) -> None:
        uit = opslagbudget.prijs_per_terabyte_opslag(dragers=[])
        self.assertEqual(uit["status"], "niet vast te stellen")


class LevensduurTest(unittest.TestCase):
    def test_maanden_tot_vol(self) -> None:
        uit = opslagbudget.levensduur_van_een_volume(
            capaciteit_bytes=10 * TB, vrij_bytes=2 * TB, groei_bytes_per_maand=0.5 * TB,
            nu="2026-12-18")
        self.assertEqual(uit["nummer"], 2286)
        self.assertEqual(uit["maanden_tot_vol"], 4)
        self.assertEqual(uit["verwachte_datum_vol"], "2027-04-17")

    def test_zonder_groei_geen_schatting(self) -> None:
        uit = opslagbudget.levensduur_van_een_volume(capaciteit_bytes=10 * TB,
                                                      groei_bytes_per_maand=0)
        self.assertEqual(uit["status"], "niet vast te stellen")


class RuimteVoorRuwTest(unittest.TestCase):
    def test_reservering(self) -> None:
        uit = opslagbudget.ruimte_voor_ruwe_bestanden(totaal_bytes=10 * TB, aandeel_ruw=0.6)
        self.assertEqual(uit["nummer"], 2287)
        self.assertEqual(uit["ruw_bytes"], int(10 * TB * 0.6))
        self.assertEqual(uit["overig_bytes"], 10 * TB - int(10 * TB * 0.6))

    def test_ongeldig_aandeel_wordt_geweigerd(self) -> None:
        with self.assertRaises(opslagbudget.OpslagbudgetError):
            opslagbudget.ruimte_voor_ruwe_bestanden(totaal_bytes=10 * TB, aandeel_ruw=1.5)


class BewaartermijnTest(unittest.TestCase):
    def test_bewaartermijn_past_in_het_budget(self) -> None:
        uit = opslagbudget.bewaartermijn_meetellen(budget_bytes=100 * GB,
                                                   verbruik_per_dag_bytes=10 * GB,
                                                   bewaartermijn_dagen=5)
        self.assertEqual(uit["nummer"], 2288)
        self.assertEqual(uit["status"], "goed")
        self.assertEqual(uit["benodigd_bytes"], 50 * GB)

    def test_budget_loopt_te_vroeg_vol(self) -> None:
        uit = opslagbudget.bewaartermijn_meetellen(budget_bytes=100 * GB,
                                                   verbruik_per_dag_bytes=30 * GB,
                                                   bewaartermijn_dagen=5)
        self.assertEqual(uit["status"], "afwijking")
        self.assertFalse(uit["op_tijd"])

    def test_zonder_dagverbruik(self) -> None:
        uit = opslagbudget.bewaartermijn_meetellen(budget_bytes=100 * GB,
                                                   verbruik_per_dag_bytes=0,
                                                   bewaartermijn_dagen=5)
        self.assertEqual(uit["status"], "niet vast te stellen")


class SeizoenspiekenTest(unittest.TestCase):
    def test_piek_herkend(self) -> None:
        gebeurtenissen = []
        for maand in range(1, 13):
            # december (12) is structureel drukker dan de rest
            bytes_ = 30 * GB if maand == 12 else 10 * GB
            gebeurtenissen.append({"datum": f"2025-{maand:02d}-15", "bytes": bytes_})
            gebeurtenissen.append({"datum": f"2026-{maand:02d}-15", "bytes": bytes_})
        uit = opslagbudget.seizoenspieken_voorspellen(gebeurtenissen)
        self.assertEqual(uit["nummer"], 2289)
        self.assertIn(12, uit["piekmaanden"])

    def test_te_korte_reeks(self) -> None:
        uit = opslagbudget.seizoenspieken_voorspellen(
            [{"datum": "2026-11-01", "bytes": GB}, {"datum": "2026-12-01", "bytes": GB}])
        self.assertEqual(uit["status"], "niet vast te stellen")


class KoudeOpslagTest(unittest.TestCase):
    def test_koud_goedkoper_dan_warm(self) -> None:
        uit = opslagbudget.kosten_van_koude_opslag(tb=10.0)
        self.assertEqual(uit["nummer"], 2290)
        self.assertTrue(uit["koud_goedkoper"])
        self.assertGreater(uit["verschil"], 0)

    def test_zonder_terabytes(self) -> None:
        uit = opslagbudget.kosten_van_koude_opslag(tb=0)
        self.assertEqual(uit["status"], "niet vast te stellen")


class BudgetoverschrijdingTest(unittest.TestCase):
    def test_dreigende_overschrijding(self) -> None:
        uit = opslagbudget.budgetoverschrijding_melden(productie="P001", budget_bytes=100 * GB,
                                                       verbruik_bytes=80 * GB,
                                                       verwachte_groei_bytes=30 * GB)
        self.assertEqual(uit["nummer"], 2291)
        self.assertEqual(uit["status"], "afwijking")
        self.assertTrue(uit["dreigt"])
        self.assertEqual(uit["overschrijding_bytes"], 10 * GB)

    def test_binnen_budget(self) -> None:
        uit = opslagbudget.budgetoverschrijding_melden(productie="P001", budget_bytes=100 * GB,
                                                       verbruik_bytes=50 * GB,
                                                       verwachte_groei_bytes=10 * GB)
        self.assertEqual(uit["status"], "goed")


class RuimteVrijgevenTest(unittest.TestCase):
    def test_verlopen_partij_geeft_ruimte_vrij(self) -> None:
        uit = opslagbudget.ruimte_vrijgeven_op_termijn(
            [{"productie": "oud", "bytes": 5 * TB, "datum": "2025-01-01"},
             {"productie": "nieuw", "bytes": 3 * TB, "datum": "2026-12-01"}],
            termijn_dagen=30, nu="2026-12-18")
        self.assertEqual(uit["nummer"], 2292)
        self.assertEqual([r["productie"] for r in uit["vrij_te_geven"]], ["oud"])
        self.assertEqual(uit["vrij_te_geven_bytes"], 5 * TB)

    def test_zonder_datums(self) -> None:
        uit = opslagbudget.ruimte_vrijgeven_op_termijn([{"productie": "x", "bytes": GB}],
                                                       termijn_dagen=30)
        self.assertEqual(uit["status"], "niet vast te stellen")

    def test_ongeldige_datum_wordt_geweigerd(self) -> None:
        with self.assertRaises(opslagbudget.OpslagbudgetError):
            opslagbudget.ruimte_vrijgeven_op_termijn(
                [{"productie": "x", "bytes": GB, "datum": "geen-datum"}], termijn_dagen=30)


class BesteldVersusAanwezigTest(unittest.TestCase):
    def test_alles_aanwezig(self) -> None:
        uit = opslagbudget.besteld_versus_aanwezig(
            [{"label": "SSD-A", "capaciteit_bytes": TB}],
            [{"label": "SSD-A", "capaciteit_bytes": TB}])
        self.assertEqual(uit["nummer"], 2293)
        self.assertEqual(uit["status"], "goed")
        self.assertEqual(uit["in_afwachting"], [])

    def test_bestelling_nog_onderweg(self) -> None:
        uit = opslagbudget.besteld_versus_aanwezig(
            [{"label": "SSD-A", "capaciteit_bytes": TB},
             {"label": "SSD-B", "capaciteit_bytes": TB}],
            [{"label": "SSD-A", "capaciteit_bytes": TB}])
        self.assertEqual(uit["status"], "afwijking")
        self.assertEqual(uit["in_afwachting"], ["SSD-B"])

    def test_niets_om_te_vergelijken(self) -> None:
        uit = opslagbudget.besteld_versus_aanwezig([], [])
        self.assertEqual(uit["status"], "niet vast te stellen")


class DagVanVolloppingTest(unittest.TestCase):
    def test_dagen_en_datum(self) -> None:
        uit = opslagbudget.dag_van_vollopping(vrij_bytes=10 * TB, groei_bytes_per_dag=TB,
                                              nu="2026-12-18")
        self.assertEqual(uit["nummer"], 2294)
        self.assertEqual(uit["dagen_tot_vol"], 10)
        self.assertEqual(uit["datum_vol"], "2026-12-28")

    def test_zonder_tempo(self) -> None:
        uit = opslagbudget.dag_van_vollopping(vrij_bytes=10 * TB, groei_bytes_per_dag=0)
        self.assertEqual(uit["status"], "niet vast te stellen")

    def test_al_vol(self) -> None:
        uit = opslagbudget.dag_van_vollopping(vrij_bytes=0, groei_bytes_per_dag=TB)
        self.assertEqual(uit["status"], "afwijking")


class KostenPerOpnameUurTest(unittest.TestCase):
    def test_kosten_per_uur(self) -> None:
        uit = opslagbudget.kosten_per_opname_uur(kosten_per_tb_jaar=100.0, bytes_per_uur=100 * GB)
        self.assertEqual(uit["nummer"], 2295)
        self.assertAlmostEqual(uit["tb_per_uur"], 0.1)
        self.assertAlmostEqual(uit["kosten_per_uur"], 10.0)

    def test_zonder_tarief(self) -> None:
        uit = opslagbudget.kosten_per_opname_uur(kosten_per_tb_jaar=0, bytes_per_uur=100 * GB)
        self.assertEqual(uit["status"], "niet vast te stellen")

    def test_zonder_bytes_per_uur(self) -> None:
        uit = opslagbudget.kosten_per_opname_uur(kosten_per_tb_jaar=100.0, bytes_per_uur=0)
        self.assertEqual(uit["status"], "niet vast te stellen")


class NoodreserveTest(unittest.TestCase):
    def test_reserve_onaangeroerd(self) -> None:
        uit = opslagbudget.noodreserve_inbouwen(capaciteit_bytes=100 * GB,
                                                verbruikt_bytes=85 * GB,
                                                reserve_procent=10.0)
        self.assertEqual(uit["nummer"], 2296)
        self.assertEqual(uit["reserve_bytes"], 10 * GB)
        self.assertFalse(uit["aangesproken"])
        self.assertEqual(uit["status"], "goed")

    def test_reserve_aangesproken(self) -> None:
        uit = opslagbudget.noodreserve_inbouwen(capaciteit_bytes=100 * GB,
                                                verbruikt_bytes=95 * GB,
                                                reserve_procent=10.0)
        self.assertTrue(uit["aangesproken"])
        self.assertEqual(uit["status"], "afwijking")

    def test_reserve_van_honderd_procent_wordt_geweigerd(self) -> None:
        with self.assertRaises(opslagbudget.OpslagbudgetError):
            opslagbudget.noodreserve_inbouwen(capaciteit_bytes=100 * GB,
                                              verbruikt_bytes=1, reserve_procent=100)


class DagbudgetOpDeSetTest(MetWerkmap):
    def test_binnen_dagbudget(self) -> None:
        uit = opslagbudget.dagbudget_op_de_set(dagbudget_bytes=100 * GB, verbruik_bytes=50 * GB)
        self.assertEqual(uit["nummer"], 2297)
        self.assertEqual(uit["status"], "goed")

    def test_over_dagbudget(self) -> None:
        uit = opslagbudget.dagbudget_op_de_set(dagbudget_bytes=100 * GB, verbruik_bytes=150 * GB)
        self.assertEqual(uit["status"], "afwijking")

    def test_verbruik_van_de_dag_uit_de_geschiedenis(self) -> None:
        pad = _schrijf_geschiedenis(self.basis / "h.jsonl", [
            {"utc": "2026-12-18T10:00:00+00:00", "bytes": 40 * GB},
            {"utc": "2026-12-18T12:00:00+00:00", "bytes": 30 * GB},
            {"utc": "2026-12-17T10:00:00+00:00", "bytes": 90 * GB},
        ])
        uit = opslagbudget.dagbudget_op_de_set(dagbudget_bytes=100 * GB,
                                               geschiedenis_pad=pad, datum="2026-12-18")
        self.assertEqual(uit["verbruik_bytes"], 70 * GB)


class ExtraRuimteProxiesTest(unittest.TestCase):
    def test_proxies_erbij(self) -> None:
        uit = opslagbudget.extra_ruimte_voor_proxies(bruto_bytes=100 * GB, proxy_factor=0.15)
        self.assertEqual(uit["nummer"], 2298)
        self.assertEqual(uit["proxy_bytes"], 15 * GB)
        self.assertEqual(uit["totaal_bytes"], 115 * GB)

    def test_zonder_bruto(self) -> None:
        uit = opslagbudget.extra_ruimte_voor_proxies(bruto_bytes=0)
        self.assertEqual(uit["status"], "niet vast te stellen")


class CloudNaastSchijfTest(unittest.TestCase):
    def test_cloud_goedkoper(self) -> None:
        uit = opslagbudget.cloudopslag_naast_schijf(tb=10.0, cloud_per_tb_maand=5.0,
                                                    schijf_per_tb_jaar=200.0, jaren=1)
        self.assertEqual(uit["nummer"], 2299)
        self.assertEqual(uit["cloud_bedrag"], 600.0)
        self.assertEqual(uit["schijf_bedrag"], 2000.0)
        self.assertEqual(uit["goedkoopste"], "cloud")

    def test_zonder_tarief(self) -> None:
        uit = opslagbudget.cloudopslag_naast_schijf(tb=10.0, cloud_per_tb_maand=None,
                                                    schijf_per_tb_jaar=200.0)
        self.assertEqual(uit["status"], "niet vast te stellen")


class MeerjarenprognoseTest(unittest.TestCase):
    def test_bijkoop_nodig(self) -> None:
        uit = opslagbudget.meerjarenprognose_opslag(start_bytes=10 * TB, groei_per_jaar=5 * TB,
                                                    capaciteit_bytes=12 * TB, jaren=3,
                                                    aankoop_stap_bytes=5 * TB)
        self.assertEqual(uit["nummer"], 2300)
        self.assertEqual(uit["status"], "afwijking")
        eerste = uit["prognose"][0]
        self.assertEqual(eerste["verwacht_bytes"], 15 * TB)
        self.assertEqual(eerste["aan_te_kopen_stappen"], 1)

    def test_zonder_groei_geen_prognose(self) -> None:
        uit = opslagbudget.meerjarenprognose_opslag(start_bytes=10 * TB, groei_per_jaar=None,
                                                    capaciteit_bytes=12 * TB)
        self.assertEqual(uit["status"], "niet vast te stellen")

    def test_zonder_capaciteit_geen_aankoopadvies(self) -> None:
        uit = opslagbudget.meerjarenprognose_opslag(start_bytes=10 * TB, groei_per_jaar=2 * TB,
                                                    jaren=2)
        self.assertEqual(uit["status"], "goed")
        self.assertIsNone(uit["capaciteit_bytes"])
        self.assertEqual(uit["eind_bytes"], 14 * TB)


if __name__ == "__main__":
    unittest.main()
