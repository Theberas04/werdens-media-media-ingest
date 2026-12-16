"""Tests voor groep L (250-boek 188-203): kiosk, behuizing en stroom."""
from __future__ import annotations

import json
import tempfile
import unittest
import wave
from datetime import datetime
from pathlib import Path

from werkspoor import kiosk_behuizing as kb
class KioskTest(unittest.TestCase):
    def test_kioskmodus_zonder_uitgang_met_een_uitweg(self) -> None:
        uit = kb.kioskmodus(uitweg_code="1234")
        self.assertTrue(uit["zonder_uitgang"])
        self.assertTrue(uit["route_geldig"])
        self.assertEqual(uit["waarschuwingen"], [])

    def test_kioskmodus_met_afsluitknop_is_geen_kiosk(self) -> None:
        uit = kb.kioskmodus(afsluitknop=True)
        self.assertFalse(uit["zonder_uitgang"])

    def test_kioskmodus_zonder_uitweg_waarschuwt(self) -> None:
        uit = kb.kioskmodus(ontsnappingsroute="", uitweg_code="")
        self.assertTrue(uit["waarschuwingen"])

    def test_kioskmodus_zonder_volledig_scherm_waarschuwt(self) -> None:
        uit = kb.kioskmodus(volledig_scherm=False, uitweg_code="1234")
        self.assertIn("volledig scherm", " ".join(uit["waarschuwingen"]))

    def test_grote_knop_haalt_de_mm_norm(self) -> None:
        uit = kb.grote_knoppen(24, 1920, 1080, knop_px=100, minimum_mm=15.0)
        self.assertGreater(uit["ppi"], 0)
        self.assertTrue(uit["voldoende"])
        self.assertGreaterEqual(uit["knop_mm"], 15.0)

    def test_kleine_knop_haalt_de_norm_niet_en_geeft_advies(self) -> None:
        uit = kb.grote_knoppen(24, 1920, 1080, knop_px=40, minimum_mm=15.0)
        self.assertFalse(uit["voldoende"])
        self.assertGreater(uit["aanbevolen_knop_px"], 40)


class SignaalTest(unittest.TestCase):
    def test_statuslampje_klaar_is_groen(self) -> None:
        self.assertEqual(kb.statuslampje(["klaar"])["kleur"], "groen")

    def test_statuslampje_fout_wint_van_klaar(self) -> None:
        self.assertEqual(kb.statuslampje(["klaar", "fout"])["kleur"], "rood")
        self.assertEqual(kb.statuslampje(["klaar", "fout"])["zwaarste"], "fout")

    def test_statuslampje_bezig_wint_van_wacht(self) -> None:
        self.assertEqual(kb.statuslampje(["wacht", "bezig"])["kleur"], "blauw")

    def test_statuslampje_leeg_is_uit(self) -> None:
        self.assertEqual(kb.statuslampje([])["kleur"], "uit")

    def test_statuslampje_meldt_onbekende_toestand(self) -> None:
        uit = kb.statuslampje(["klaar", "raar"])
        self.assertEqual(uit["onbekend"], ["raar"])


class GeluidssignaalTest(unittest.TestCase):
    def setUp(self) -> None:
        self.map = Path(tempfile.mkdtemp())

    def test_geluidssignaal_schrijft_een_echte_wav(self) -> None:
        uit = kb.geluidssignaal(self.map, duur_ms=200, frequentie_hz=1000)
        pad = Path(uit["pad"])
        self.assertTrue(pad.is_file())
        self.assertEqual(uit["frames"], int(44100 * 0.2))
        with wave.open(str(pad), "rb") as wav:
            self.assertEqual(wav.getnchannels(), 1)
            self.assertEqual(wav.getframerate(), 44100)
            self.assertEqual(wav.getnframes(), uit["frames"])

    def test_geluidssignaal_weigert_een_map_die_niet_bestaat(self) -> None:
        with self.assertRaises(NotADirectoryError):
            kb.geluidssignaal(self.map / "bestaat-niet")

    def test_geluidssignaal_weigert_een_duur_van_nul(self) -> None:
        with self.assertRaises(ValueError):
            kb.geluidssignaal(self.map, duur_ms=0)


class StroomTest(unittest.TestCase):
    def test_voedingscontrole_rekent_met_rendement(self) -> None:
        uit = kb.voedingscontrole(100, 200, drempel_minuten=10)
        self.assertAlmostEqual(uit["restminuten"], 27.0, delta=0.2)
        self.assertFalse(uit["waarschuwing"])

    def test_voedingscontrole_waarschuwt_bij_bijna_leeg(self) -> None:
        uit = kb.voedingscontrole(10, 200, drempel_minuten=10)
        self.assertTrue(uit["waarschuwing"])
        self.assertIn("af", uit["tekst"])

    def test_voedingscontrole_weigert_verbruik_nul(self) -> None:
        with self.assertRaises(ValueError):
            kb.voedingscontrole(100, 0)

    def test_nette_afsluiting_kan_een_klein_bestand_afmaken(self) -> None:
        uit = kb.nette_afsluiting(20, 1000, 100)
        self.assertTrue(uit["kan_afmaken"])

    def test_nette_afsluiting_stopt_als_het_te_krap_is(self) -> None:
        uit = kb.nette_afsluiting(5, 1000, 100)
        self.assertFalse(uit["kan_afmaken"])
        self.assertIn("opnieuw", uit["plan"])

    def test_temperatuur_behuizing_ziet_te_warm(self) -> None:
        self.assertFalse(kb.temperatuur_behuizing([20, 30, 41], grens=45)["te_warm"])
        self.assertTrue(kb.temperatuur_behuizing([20, 50], grens=45)["te_warm"])

    def test_temperatuur_behuizing_zonder_metingen_verzint_niets(self) -> None:
        uit = kb.temperatuur_behuizing([])
        self.assertIsNone(uit["max"])
        self.assertIn("niet te beoordelen", uit["tekst"])

    def test_temperatuur_behuizing_rekent_de_luchtstroom_uit(self) -> None:
        uit = kb.temperatuur_behuizing([30], vermogen_w=100, delta_t_k=10)
        # 100 W / (1.2 x 1005 x 10) = 0.00829 m3/s -> ongeveer 29.9 m3 per uur.
        self.assertAlmostEqual(uit["luchtstroom_m3_per_uur"], 29.9, delta=0.3)


class BehuizingTest(unittest.TestCase):
    def setUp(self) -> None:
        self.map = Path(tempfile.mkdtemp())

    def test_behuizing_schrijft_een_plan_weg(self) -> None:
        uit = kb.behuizing(self.map, hoogte_mm=400, breedte_mm=300, diepte_mm=350)
        pad = Path(uit["pad"])
        self.assertTrue(pad.is_file())
        plan = json.loads(pad.read_text(encoding="utf-8"))
        self.assertEqual(plan["afmetingen_mm"]["diepte"], 350)
        self.assertTrue(plan["vergrendeling"]["slot"])

    def test_behuizing_waarschuwt_bij_een_te_ondiepe_kast(self) -> None:
        uit = kb.behuizing(self.map, hoogte_mm=400, breedte_mm=300, diepte_mm=200)
        self.assertTrue(uit["waarschuwingen"])

    def test_kabelcontrole_meldt_wat_losgeraakt_is(self) -> None:
        uit = kb.kabelcontrole(["SSD-A", "SSD-B", "LEZER"], ["SSD-A", "LEZER"])
        self.assertEqual(uit["losgeraakt"], ["SSD-B"])
        self.assertFalse(uit["compleet"])

    def test_kabelcontrole_meldt_iets_nieuws(self) -> None:
        uit = kb.kabelcontrole(["SSD-A"], ["SSD-A", "NIEUW"])
        self.assertEqual(uit["nieuw"], ["NIEUW"])
        self.assertTrue(uit["compleet"])


class BeheerTest(unittest.TestCase):
    def setUp(self) -> None:
        self.map = Path(tempfile.mkdtemp())

    def test_autostart_schrijft_een_dienst_met_het_programma(self) -> None:
        uit = kb.autostart(self.map, programma="/opt/inname/start.sh")
        pad = Path(uit["pad"])
        self.assertTrue(pad.is_file())
        inhoud = pad.read_text(encoding="utf-8")
        self.assertIn("ExecStart=/opt/inname/start.sh", inhoud)
        self.assertIn("Restart=on-failure", inhoud)

    def test_autostart_weigert_een_leeg_programma(self) -> None:
        with self.assertRaises(ValueError):
            kb.autostart(self.map, programma="")

    def test_onderhoudsmodus_opent_met_de_juiste_code(self) -> None:
        uit = kb.onderhoudsmodus("1234", juiste_code="1234", duur_minuten=30,
                                 nu=datetime(2026, 12, 16, 10, 0))
        self.assertTrue(uit["toegestaan"])
        self.assertEqual(uit["verloopt"], "2026-12-16T10:30:00")

    def test_onderhoudsmodus_blijft_dicht_bij_een_verkeerde_code(self) -> None:
        uit = kb.onderhoudsmodus("0000", juiste_code="1234")
        self.assertFalse(uit["toegestaan"])
        self.assertIsNone(uit["verloopt"])


class SchermTest(unittest.TestCase):
    def test_staand_scherm_kiest_de_hoge_maat(self) -> None:
        uit = kb.staand_scherm(1920, 1080, elementen=[("kop", 120), ("status", 80)])
        self.assertEqual(uit["verticale_breedte"], 1080)
        self.assertEqual(uit["verticale_hoogte"], 1920)
        self.assertEqual(uit["ruimte_over_px"], 1720)
        self.assertTrue(uit["past"])

    def test_staand_scherm_zegt_het_als_het_niet_past(self) -> None:
        uit = kb.staand_scherm(1920, 1080, elementen=[("groot", 2000)])
        self.assertFalse(uit["past"])

    def test_aanraakkalibratie_keurt_een_goede_meting_goed(self) -> None:
        uit = kb.aanraakkalibratie([{"verwacht": [100, 100], "gemeten": [103, 101]}],
                                   tolerantie_px=10)
        self.assertTrue(uit["goed"])
        self.assertAlmostEqual(uit["max_afwijking_px"], 3.2, delta=0.1)
        self.assertAlmostEqual(uit["verschuiving"]["dx"], 3.0, delta=0.1)

    def test_aanraakkalibratie_keurt_een_grote_afwijking_af(self) -> None:
        uit = kb.aanraakkalibratie([{"verwacht": [0, 0], "gemeten": [50, 50]}],
                                   tolerantie_px=10)
        self.assertFalse(uit["goed"])

    def test_aanraakkalibratie_zonder_metingen_zegt_dat(self) -> None:
        self.assertIn("Geen metingen", kb.aanraakkalibratie([])["tekst"])

    def test_zonder_toetsenbord_meldt_de_ontbrekende_routes(self) -> None:
        uit = kb.zonder_toetsenbord({"innemen": True, "scherm sluiten": False})
        self.assertFalse(uit["volledig"])
        self.assertEqual(uit["ontbreekt"], ["scherm sluiten"])
        vol = kb.zonder_toetsenbord({"innemen": True, "stopzetten": True})
        self.assertTrue(vol["volledig"])

    def test_nachtmodus_gebruikt_de_klok(self) -> None:
        nacht = kb.nachtmodus(100, uur=2)
        self.assertTrue(nacht["nacht"])
        self.assertEqual(nacht["doel_pct"], 20)
        dag = kb.nachtmodus(100, uur=12, licht_lux=500)
        self.assertFalse(dag["nacht"])
        self.assertEqual(dag["doel_pct"], 100)

    def test_nachtmodus_gebruikt_ook_het_licht(self) -> None:
        uit = kb.nachtmodus(100, uur=12, licht_lux=10, drempel_lux=30)
        self.assertTrue(uit["nacht"])


class VerbruikTest(unittest.TestCase):
    def test_stroomverbruik_rekent_kwh_en_kosten_uit(self) -> None:
        uit = kb.stroomverbruik([{"naam": "pc", "watt": 200}, {"naam": "scherm", "watt": 30}],
                                uren_per_dag=8, tarief_per_kwh=0.35)
        self.assertEqual(uit["totaal_watt"], 230.0)
        self.assertAlmostEqual(uit["kwh_per_dag"], 1.84, delta=0.001)
        self.assertAlmostEqual(uit["kosten_per_dag"], 0.644, delta=0.001)

    def test_stroomverbruik_telt_per_onderdeel(self) -> None:
        uit = kb.stroomverbruik([{"naam": "ssd", "watt": 10}], uren_per_dag=10)
        self.assertEqual(uit["per_onderdeel"][0]["naam"], "ssd")
        self.assertAlmostEqual(uit["per_onderdeel"][0]["kwh_per_dag"], 0.1, delta=0.001)


class TabelTest(unittest.TestCase):
    def test_opties_dekt_alle_zestien_nummers(self) -> None:
        nummers = [nummer for nummer, _, _ in kb.OPTIES]
        self.assertEqual(nummers, list(range(188, 204)))

    def test_beschrijf_noemt_de_titel_en_een_functie(self) -> None:
        tekst = kb.beschrijf()
        self.assertIn("Kiosk", tekst)
        self.assertIn("kioskmodus", tekst)
        self.assertIn("stroomverbruik", tekst)

    def test_elke_functie_in_de_tabel_bestaat_echt(self) -> None:
        for _, _, functie in kb.OPTIES:
            self.assertTrue(hasattr(kb, functie), functie)


if __name__ == "__main__":
    unittest.main()
