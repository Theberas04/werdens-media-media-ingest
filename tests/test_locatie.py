"""Toetsen op de locatie van de flightcase: opbouwen, lezen, rekenen en beschrijven.

De koffer verhuist met de productie mee, dus de studio moet uit de locatie kunnen opmaken waar hij
staat. Deze tests dekken drie soorten gevallen: het gewone gebruik, de grensgevallen (nul, de
evenaar, precies 180 graden oost) en de foutgevallen (een half ingevulde of onmogelijke locatie moet
geweigerd worden, niet stil doorgaan).
"""
from __future__ import annotations

import unittest

from applicatie.locatie import (
    AARDSTRAAL_KM, LEEG, afstand_km, afstand_tekst, beschrijf, heeft_coordinaten,
    kaart_url, kompasrichting, locatie_regel, locatie_tekst, maak_locatie,
)

# Twee bekende punten om de afstand en de richting aan te toetsen.
AMSTERDAM = maak_locatie(naam="Amsterdam", lat=52.3791, lon=4.9003)
UTRECHT = maak_locatie(naam="Utrecht", lat=52.0907, lon=5.1214)


class MaakLocatieTest(unittest.TestCase):
    def test_alles_leeg_geeft_een_lege_locatie(self):
        self.assertEqual(maak_locatie(), {})
        self.assertEqual(maak_locatie(naam="", adres="", lat=None, lon=None), {})

    def test_alleen_naam(self):
        self.assertEqual(maak_locatie(naam="Set 2"), {"naam": "Set 2"})

    def test_naam_en_adres_worden_getrimd(self):
        self.assertEqual(maak_locatie(naam="  Set 2  ", adres="  Studio Hilversum "),
                         {"naam": "Set 2", "adres": "Studio Hilversum"})

    def test_lege_velden_worden_weggelaten(self):
        # Een spatie is geen inhoud: die mag niet als lege tekst in het antwoord staan.
        self.assertEqual(maak_locatie(naam="   ", adres=""), {})

    def test_volledige_locatie(self):
        self.assertEqual(maak_locatie(naam="Set 2", adres="Studio Hilversum", lat=52.0907, lon=5.1214),
                         {"naam": "Set 2", "adres": "Studio Hilversum", "lat": 52.0907, "lon": 5.1214})

    def test_coordinaten_uit_tekst_worden_getallen(self):
        locatie = maak_locatie(lat="52.0907", lon="5.1214")
        self.assertEqual(locatie["lat"], 52.0907)
        self.assertEqual(locatie["lon"], 5.1214)
        self.assertIsInstance(locatie["lat"], float)

    def test_gehele_getallen_worden_floats(self):
        locatie = maak_locatie(lat=52, lon=5)
        self.assertEqual(locatie["lat"], 52.0)
        self.assertIsInstance(locatie["lon"], float)

    def test_alleen_lat_is_een_fout(self):
        with self.assertRaises(ValueError):
            maak_locatie(lat=52.0)

    def test_alleen_lon_is_een_fout(self):
        with self.assertRaises(ValueError):
            maak_locatie(lon=5.0)

    def test_lat_buiten_de_grenzen(self):
        with self.assertRaises(ValueError):
            maak_locatie(lat=90.5, lon=5.0)
        with self.assertRaises(ValueError):
            maak_locatie(lat=-90.5, lon=5.0)

    def test_lon_buiten_de_grenzen(self):
        with self.assertRaises(ValueError):
            maak_locatie(lat=52.0, lon=180.5)
        with self.assertRaises(ValueError):
            maak_locatie(lat=52.0, lon=-180.5)

    def test_niet_als_getal_te_lezen(self):
        with self.assertRaises(ValueError):
            maak_locatie(lat="noord", lon="oost")
        with self.assertRaises(ValueError):
            maak_locatie(lat=52.0, lon=object())

    def test_grensgevallen_precies_op_de_grenzen(self):
        # Precies op de evenaar, de polen en de datumgrens is nog geldig; eroverheen niet.
        self.assertEqual(maak_locatie(lat=0, lon=0), {"lat": 0.0, "lon": 0.0})
        self.assertEqual(maak_locatie(lat=90, lon=0)["lat"], 90.0)
        self.assertEqual(maak_locatie(lat=-90, lon=0)["lat"], -90.0)
        self.assertEqual(maak_locatie(lat=0, lon=180)["lon"], 180.0)
        self.assertEqual(maak_locatie(lat=0, lon=-180)["lon"], -180.0)


class HeeftCoordinatenTest(unittest.TestCase):
    def test_lege_locatie_heeft_geen_coordinaten(self):
        self.assertFalse(heeft_coordinaten({}))
        self.assertFalse(heeft_coordinaten(LEEG))
        self.assertFalse(heeft_coordinaten(None))

    def test_naam_zonder_coordinaten(self):
        self.assertFalse(heeft_coordinaten(maak_locatie(naam="Set 2")))

    def test_nul_is_een_echt_coordinaat(self):
        # 0 is "onwaar" in een simpele if, maar de evenaar is wel degelijk een plek.
        self.assertTrue(heeft_coordinaten(maak_locatie(lat=0, lon=0)))

    def test_alleen_een_halve_locatie_telt_niet(self):
        self.assertFalse(heeft_coordinaten({"lat": 52.0, "lon": None}))
        self.assertFalse(heeft_coordinaten({"lat": None, "lon": 5.0}))

    def test_echte_coordinaten(self):
        self.assertTrue(heeft_coordinaten(UTRECHT))


class LocatieTekstTest(unittest.TestCase):
    def test_naam_en_adres_met_komma(self):
        self.assertEqual(locatie_tekst(maak_locatie(naam="Set 2", adres="Studio Hilversum")),
                         "Set 2, Studio Hilversum")

    def test_alleen_naam(self):
        self.assertEqual(locatie_tekst(maak_locatie(naam="Set 2")), "Set 2")

    def test_alleen_adres(self):
        self.assertEqual(locatie_tekst(maak_locatie(adres="Studio Hilversum")), "Studio Hilversum")

    def test_alleen_coordinaten(self):
        self.assertEqual(locatie_tekst(maak_locatie(lat=52.0907, lon=5.1214)), "52.0907, 5.1214")

    def test_niets_is_een_lege_tekst(self):
        self.assertEqual(locatie_tekst({}), "")
        self.assertEqual(locatie_tekst(LEEG), "")

    def test_coordinaten_gaan_achter_de_tekst_niets_dubbel(self):
        # Met tekst én coördinaten toont locatie_tekst alleen de tekst.
        self.assertEqual(locatie_tekst(maak_locatie(naam="Set 2", lat=52.0907, lon=5.1214)), "Set 2")


class LocatieRegelTest(unittest.TestCase):
    def test_naam_adres_en_coordinaten(self):
        self.assertEqual(
            locatie_regel(maak_locatie(naam="Set 2", adres="Studio Hilversum", lat=52.0907, lon=5.1214)),
            "Set 2, Studio Hilversum (52.0907, 5.1214)")

    def test_alleen_naam_en_adres(self):
        self.assertEqual(locatie_regel(maak_locatie(naam="Set 2", adres="Studio Hilversum")),
                         "Set 2, Studio Hilversum")

    def test_alleen_coordinaten(self):
        self.assertEqual(locatie_regel(maak_locatie(lat=52.0907, lon=5.1214)), "52.0907, 5.1214")

    def test_niets_is_locatie_niet_gemeld(self):
        self.assertEqual(locatie_regel({}), "locatie niet gemeld")
        self.assertEqual(locatie_regel(LEEG), "locatie niet gemeld")

    def test_coordinaten_staan_maar_een_keer_in_de_regel(self):
        regel = locatie_regel(maak_locatie(naam="Set 2", lat=52.0907, lon=5.1214))
        self.assertEqual(regel, "Set 2 (52.0907, 5.1214)")
        self.assertEqual(regel.count("52.0907"), 1)


class KaartUrlTest(unittest.TestCase):
    def test_url_met_vier_decimalen(self):
        self.assertEqual(
            kaart_url(maak_locatie(lat=52.0907, lon=5.1214)),
            "https://www.openstreetmap.org/?mlat=52.0907&mlon=5.1214#map=15/52.0907/5.1214")

    def test_afronden_op_vier_decimalen(self):
        self.assertEqual(
            kaart_url(maak_locatie(lat=52.09074999, lon=5.121441)),
            "https://www.openstreetmap.org/?mlat=52.0907&mlon=5.1214#map=15/52.0907/5.1214")

    def test_zonder_coordinaten_geen_url(self):
        self.assertEqual(kaart_url(maak_locatie(naam="Set 2")), "")
        self.assertEqual(kaart_url({}), "")


class AfstandKmTest(unittest.TestCase):
    def test_bekende_afstand_amsterdam_utrecht(self):
        # Narekening: met de haversine over 6371,0088 km komt er ongeveer 35,4 km uit. Dat ligt in
        # het bereik 34 tot 36 km dat in de opdracht staat, dus we toetsen daarop.
        km = afstand_km(AMSTERDAM, UTRECHT)
        self.assertIsNotNone(km)
        self.assertGreaterEqual(km, 34.0)
        self.assertLessEqual(km, 36.0)

    def test_twee_gelijke_punten_geven_nul(self):
        self.assertEqual(afstand_km(UTRECHT, UTRECHT), 0.0)
        self.assertEqual(afstand_km(AMSTERDAM, AMSTERDAM), 0.0)

    def test_recht_over_de_evenaar(self):
        west = maak_locatie(lat=0, lon=0)
        oost = maak_locatie(lat=0, lon=1)
        # Eén lengtegraad op de evenaar is de aardstraal keer pi/180, ongeveer 111,2 km.
        self.assertAlmostEqual(afstand_km(west, oost), AARDSTRAAL_KM * 3.141592653589793 / 180, delta=0.5)

    def test_ontbrekende_coordinaten_geven_none(self):
        self.assertIsNone(afstand_km(AMSTERDAM, maak_locatie(naam="Set 2")))
        self.assertIsNone(afstand_km({}, UTRECHT))
        self.assertIsNone(afstand_km(UTRECHT, {}))


class KompasrichtingTest(unittest.TestCase):
    def test_amsterdam_naar_utrecht_is_zuidzuidoost(self):
        # Narekening van de koers (bearing): Amsterdam (52,3791 N, 4,9003 O) naar Utrecht
        # (52,0907 N, 5,1214 O). Utrecht ligt iets zuidelijker en oostelijker, en de koers komt uit
        # op ongeveer 154,8 graden; afgerond op de zestien windstreken is dat "zuidzuidoost".
        self.assertEqual(kompasrichting(AMSTERDAM, UTRECHT), "zuidzuidoost")

    def test_de_vier_windstreken(self):
        midden = maak_locatie(lat=0, lon=0)
        self.assertEqual(kompasrichting(midden, maak_locatie(lat=1, lon=0)), "noord")
        self.assertEqual(kompasrichting(midden, maak_locatie(lat=0, lon=1)), "oost")
        self.assertEqual(kompasrichting(midden, maak_locatie(lat=-1, lon=0)), "zuid")
        self.assertEqual(kompasrichting(midden, maak_locatie(lat=0, lon=-1)), "west")

    def test_de_diagonalen(self):
        midden = maak_locatie(lat=0, lon=0)
        self.assertEqual(kompasrichting(midden, maak_locatie(lat=1, lon=1)), "noordoost")
        self.assertEqual(kompasrichting(midden, maak_locatie(lat=-1, lon=1)), "zuidoost")
        self.assertEqual(kompasrichting(midden, maak_locatie(lat=-1, lon=-1)), "zuidwest")
        self.assertEqual(kompasrichting(midden, maak_locatie(lat=1, lon=-1)), "noordwest")

    def test_ontbrekende_coordinaten_geven_lege_tekst(self):
        self.assertEqual(kompasrichting(AMSTERDAM, maak_locatie(naam="Set 2")), "")
        self.assertEqual(kompasrichting({}, UTRECHT), "")


class AfstandTekstTest(unittest.TestCase):
    def test_meters_onder_een_kilometer(self):
        self.assertEqual(afstand_tekst(0.85), "ongeveer 850 m")

    def test_nul_wordt_nul_meter(self):
        # "ongeveer 0 km" zou als "heel dichtbij" lezen; "ongeveer 0 m" is eerlijker.
        self.assertEqual(afstand_tekst(0), "ongeveer 0 m")
        self.assertEqual(afstand_tekst(0.0), "ongeveer 0 m")

    def test_kilometers_boven_een_kilometer(self):
        self.assertEqual(afstand_tekst(42.0), "ongeveer 42 km")
        self.assertEqual(afstand_tekst(34.7), "ongeveer 35 km")

    def test_net_onder_een_kilometer_wordt_een_kilometer(self):
        # Ná het afronden kiezen we de eenheid, zodat dit geen "ongeveer 1000 m" wordt.
        self.assertEqual(afstand_tekst(0.9996), "ongeveer 1 km")

    def test_geen_afstand_te_meten(self):
        self.assertEqual(afstand_tekst(None), "afstand niet vast te stellen")


class BeschrijfTest(unittest.TestCase):
    def test_zonder_vanaf_is_de_locatieregel(self):
        locatie = maak_locatie(naam="Set 2", adres="Studio Hilversum", lat=52.0907, lon=5.1214)
        self.assertEqual(beschrijf(locatie), locatie_regel(locatie))

    def test_met_vanaf_noemt_afstand_en_richting(self):
        tekst = beschrijf(UTRECHT, vanaf=AMSTERDAM)
        self.assertTrue(tekst.startswith("Utrecht (52.0907, 5.1214) — "), tekst)
        self.assertIn("ongeveer 35 km", tekst)
        self.assertIn("zuidzuidoost", tekst)

    def test_vanaf_zonder_coordinaten_is_eerlijk(self):
        tekst = beschrijf(UTRECHT, vanaf=maak_locatie(naam="Set 2"))
        self.assertTrue(tekst.endswith("— afstand niet vast te stellen: coordinaten ontbreken"), tekst)

    def test_locatie_zonder_coordinaten_is_eerlijk(self):
        tekst = beschrijf(maak_locatie(naam="Set 2"), vanaf=AMSTERDAM)
        self.assertTrue(tekst.endswith("— afstand niet vast te stellen: coordinaten ontbreken"), tekst)


if __name__ == "__main__":
    unittest.main()
