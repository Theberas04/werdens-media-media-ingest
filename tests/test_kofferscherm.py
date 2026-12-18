"""Toetsen op het kofferscherm: het dashboard volgt de flightcase ook als hij ergens anders staat.

De echte waarde van dit scherm zit in twee gevallen die je niet met de hand kunt narekenen: een
koffer die op een vreemd netwerk staat (dan is er geen rechtstreeks antwoord), en het einde van een
ingest (dan moet de status op rust gaan met de uitkomst erbij). Die twee worden hier getoetst met
een klein neponderdashboard, zonder venster, zoals elders in deze map ook gebeurt.
"""
from __future__ import annotations

import socket
import tempfile
import unittest
from datetime import datetime, timedelta, timezone
from pathlib import Path

from applicatie import dashboard_ui
from applicatie.app_settings import SettingsStore
from applicatie.dashboard_ui import VIEWS, MediaIngestDashboard
from applicatie.koffermeldpunt import Meldpunt, lees_meldpunt, ontvang_status
from applicatie.kofferstatus import bouw_status, lees_status, schrijf_status
from applicatie.locatie import maak_locatie
from applicatie.notifications import machine_naam


def _vrije_poort() -> int:
    """Een poort die nu vrij is, zodat een test geen vaste poort bezet hoeft te houden."""
    with socket.socket() as doos:
        doos.bind(("127.0.0.1", 0))
        return doos.getsockname()[1]


class NepTekst:
    """Net genoeg van een label/tekstvariabele om de schermmethoden te kunnen aanroepen."""

    def __init__(self):
        self.waarden: list[str] = []

    def set(self, tekst) -> None:
        self.waarden.append(str(tekst))

    def configure(self, **velden) -> None:
        return


class NepDashboard:
    """Net genoeg van het dashboard om de koffermethoden te kunnen aanroepen.

    De methoden van het echte dashboard worden onveranderd gebruikt; dit object vult alleen de
    attributen (instellingen, proefmodus, statusbalk) en de terugverwijzingen aan die ze nodig
    hebben.
    """

    def __init__(self, settings):
        self.settings = settings
        self.test_mode = True
        self.session = {"role": "beheerder"}
        self.status_var = NepTekst()
        self.status_label = NepTekst()
        self.waarschuwingen: list[str] = []

    def _show_warning(self, tekst) -> None:
        self.waarschuwingen.append(str(tekst))

    def _koffer_pad(self):
        return MediaIngestDashboard._koffer_pad(self)

    def _mag_koffer_doel(self):
        return MediaIngestDashboard._mag_koffer_doel(self)

    def _meld_adres_invoer(self):
        return MediaIngestDashboard._meld_adres_invoer(self)

    def _meld_sleutel_invoer(self):
        return MediaIngestDashboard._meld_sleutel_invoer(self)

    def _test_koffer_verbinding(self):
        return MediaIngestDashboard._test_koffer_verbinding(self)

    def _toon_verbindingstest(self, tekst, *, gelukt):
        return MediaIngestDashboard._toon_verbindingstest(self, tekst, gelukt=gelukt)

    def _locatie(self):
        return MediaIngestDashboard._locatie(self)

    def _koffer_doel(self):
        return MediaIngestDashboard._koffer_doel(self)

    def _koffer_hartslag(self):
        return MediaIngestDashboard._koffer_hartslag(self)

    def _koffer_meld_adres(self):
        return MediaIngestDashboard._koffer_meld_adres(self)

    def _koffer_meld_sleutel(self):
        return MediaIngestDashboard._koffer_meld_sleutel(self)

    def _meldpunt_pad(self):
        return MediaIngestDashboard._meldpunt_pad(self)

    def _meldpunt_poort(self):
        return MediaIngestDashboard._meldpunt_poort(self)

    def _ververs_koffers(self):
        return MediaIngestDashboard._ververs_koffers(self)

    def _teken_meldpuntknoppen(self):
        return MediaIngestDashboard._teken_meldpuntknoppen(self)


class KofferschermTest(unittest.TestCase):
    def setUp(self):
        self.tijdelijk = tempfile.TemporaryDirectory()
        self.map = Path(self.tijdelijk.name)
        self.settings = SettingsStore(self.map / "settings.json")
        self.settings.set("koffer_status_pad", str(self.map / "kofferstatus.json"))
        self.dashboard = NepDashboard(self.settings)

    def tearDown(self):
        hartslag = getattr(self.dashboard, "_hartslag", None)
        if hartslag is not None:
            hartslag.stop(nog_een_keer=False)
        self.tijdelijk.cleanup()

    def test_het_scherm_staat_in_de_navigatie_en_heeft_de_knoppen(self):
        self.assertIn("koffer", dict(VIEWS))
        for naam in ("_render_koffer", "_koffer_stand", "_koffer_hartslag", "_koffer_afgerond",
                     "_start_statusdienst", "_stop_statusdienst", "_publiceer_kofferstatus",
                     "_meet_schijven", "_teken_koffers", "_koffer_detail"):
            self.assertTrue(callable(getattr(MediaIngestDashboard, naam, None)),
                            f"het kofferscherm mist {naam}")

    def test_statuspad_volgt_de_instelling(self):
        self.assertEqual(MediaIngestDashboard._koffer_pad(self.dashboard),
                         self.map / "kofferstatus.json")
        self.assertIsNone(MediaIngestDashboard._koffer_doel(self.dashboard))
        self.settings.set("koffer_publiceer_doel", str(self.map / "cloud"))
        self.assertEqual(MediaIngestDashboard._koffer_doel(self.dashboard), self.map / "cloud")

    def test_hartslag_zet_de_status_op_rust_met_de_uitkomst(self):
        hartslag = MediaIngestDashboard._koffer_hartslag(self.dashboard)
        hartslag.bijwerken(activiteit="inname", kaart="CAM-A-001", voortgang={"percent": 61.5})
        MediaIngestDashboard._koffer_afgerond(self.dashboard, "ok", {"files_copied": 214})
        gelezen = lees_status(hartslag.pad)
        self.assertEqual(gelezen["status"]["activiteit"], "rust")
        self.assertEqual(gelezen["status"]["laatste_controle"]["uitkomst"], "geslaagd")
        self.assertEqual(gelezen["status"]["laatste_controle"]["bestanden"], 214)
        # De voortgang wordt weggelaten in plaats van op nul gezet: een nul zou als "klaar" lezen,
        # terwijl het hier "deze koffer doet nu niets" betekent.
        self.assertNotIn("voortgang", gelezen["status"])

    def test_mislukte_ingest_komt_als_fout_in_de_status(self):
        hartslag = MediaIngestDashboard._koffer_hartslag(self.dashboard)
        MediaIngestDashboard._koffer_afgerond(self.dashboard, "error", "OSError: schijf vol")
        gelezen = lees_status(hartslag.pad)
        self.assertEqual(gelezen["status"]["activiteit"], "fout")
        self.assertIn("mislukt", gelezen["status"]["laatste_controle"]["uitkomst"])

    def test_onbereikbare_koffer_zonder_doel_is_eerlijk_geen_antwoord(self):
        gelezen = MediaIngestDashboard._koffer_stand(
            self.dashboard, {"naam": "set", "adres": "192.0.2.1", "url": "http://192.0.2.1:8080/status.json"})
        self.assertFalse(gelezen["gevonden"])
        self.assertIn("geen antwoord", gelezen["reden"])
        self.assertEqual(gelezen["naam"], "set")

    def test_onbereikbare_koffer_valt_terug_op_de_laatst_gepubliceerde_stand(self):
        doel = self.map / "cloud"
        schrijf_status(doel / "kofferstatus-set.json",
                       bouw_status(machine="Koffer-Set", activiteit="inname", kaart="CAM-B-002",
                                   voortgang={"percent": 22.0}))
        self.settings.set("koffer_publiceer_doel", str(doel))
        gelezen = MediaIngestDashboard._koffer_stand(
            self.dashboard, {"naam": "set", "adres": "192.0.2.1", "url": "http://192.0.2.1:8080/status.json"})
        self.assertTrue(gelezen["gevonden"])
        self.assertEqual(gelezen["status"]["machine"], "Koffer-Set")
        self.assertIn("laatst gepubliceerde stand", gelezen["reden"])

    def test_detailregel_wint_de_gegevens_uit_het_bericht(self):
        detail = MediaIngestDashboard._koffer_detail(self.dashboard, bouw_status(
            machine="K", versie="0.9.34", voortgang={"percent": 40.0, "files_total": 100, "mbps": 512.5},
            schijven=[{"naam": "ssd-a", "meetbaar": True, "vrij_procent": 62.0, "oordeel": "ruim"}],
            waarschuwingen=["schijf B bijna vol"], laatste_controle={"uitkomst": "geslaagd"}))
        self.assertIn("versie 0.9.34", detail)
        self.assertIn("40.0% van 100 bestanden", detail)
        self.assertIn("512.5 MB/s", detail)
        self.assertIn("ssd-a: 62.0% vrij (ruim)", detail)
        self.assertIn("laatste ingest: geslaagd", detail)
        self.assertIn("let op: schijf B bijna vol", detail)

    def test_detailregel_zegt_het_als_er_niets_is(self):
        self.assertIn("Nog geen bericht", MediaIngestDashboard._koffer_detail(self.dashboard, None))
        self.assertIn("Geen bijzonderheden",
                      MediaIngestDashboard._koffer_detail(self.dashboard,
                                                          bouw_status(machine="K")))

    def test_diensttekst_noemt_de_poort_uit_de_instellingen(self):
        tekst = MediaIngestDashboard._koffer_dienst_tekst(self.dashboard)
        self.assertIn("staat uit", tekst)
        self.assertIn(str(self.settings.get("koffer_poort")), tekst)

    def test_instellingen_weigeren_een_kapotte_kofferlijst(self):
        self.settings.set("koffers", "set=192.168.1.40, montage=192.168.1.41:8080")
        self.assertEqual(self.settings.get("koffers"), "set=192.168.1.40, montage=192.168.1.41:8080")
        with self.assertRaises(ValueError):
            self.settings.set("koffers", "set=192.168.1.40, kapot=")
        with self.assertRaises(ValueError):
            self.settings.set("koffer_poort", 70000)


class MeldpuntOpHetSchermTest(unittest.TestCase):
    """Het scherm moet de standen van het meldpunt tonen en het meldpunt kunnen aanzetten."""

    def setUp(self):
        self.tijdelijk = tempfile.TemporaryDirectory()
        self.map = Path(self.tijdelijk.name)
        self.settings = SettingsStore(self.map / "settings.json")
        self.settings.set("koffer_meldpunt_pad", str(self.map / "meldpunt"))
        self.dashboard = NepDashboard(self.settings)

    def tearDown(self):
        for naam in ("_meldpunt_dienst", "_hartslag"):
            dienst = getattr(self.dashboard, naam, None)
            if dienst is not None:
                dienst.stop() if naam == "_meldpunt_dienst" else dienst.stop(nog_een_keer=False)
        self.tijdelijk.cleanup()

    def test_het_meldpunt_pad_volgt_de_instelling(self):
        self.assertEqual(MediaIngestDashboard._meldpunt_pad(self.dashboard), self.map / "meldpunt")
        self.assertEqual(MediaIngestDashboard._meldpunt_poort(self.dashboard), 8090)

    def test_zonder_instelling_staat_het_meldpunt_naast_de_gegevensmap(self):
        self.settings.set("koffer_meldpunt_pad", "")
        self.assertEqual(MediaIngestDashboard._meldpunt_pad(self.dashboard).name, "meldpunt")

    def test_de_diensttekst_noemt_de_poort_en_het_aantal_koffers(self):
        tekst = MediaIngestDashboard._meldpunt_tekst(self.dashboard)
        self.assertIn("staat uit", tekst)
        self.assertIn("8090", tekst)
        self.assertIn("0 koffer(s)", tekst)
        ontvang_status(MediaIngestDashboard._meldpunt_pad(self.dashboard),
                       bouw_status(machine="Koffer-Set A", activiteit="inname"))
        tekst = MediaIngestDashboard._meldpunt_tekst(self.dashboard)
        self.assertIn("1 koffer(s)", tekst)
        self.assertIn("1 met een vers bericht", tekst)

    def test_een_verouderde_stand_wordt_als_verouderd_geteld(self):
        pad = MediaIngestDashboard._meldpunt_pad(self.dashboard)
        oud = (datetime.now(timezone.utc) - timedelta(hours=3)).isoformat(timespec="seconds")
        schrijf_status(pad / "kofferstatus-Koffer-Nacht.json",
                       dict(bouw_status(machine="Koffer-Nacht"), ontvangen=oud))
        tekst = MediaIngestDashboard._meldpunt_tekst(self.dashboard)
        self.assertIn("0 met een vers bericht", tekst)
        regel = lees_meldpunt(pad)[0]
        self.assertTrue(regel["verouderd"])
        self.assertIn("3 uur", regel["reden"])

    def test_het_meldpunt_start_en_stopt_en_neemt_de_poort_uit_de_instellingen(self):
        self.settings.set("koffer_meldpunt_poort", _vrije_poort())
        MediaIngestDashboard._start_meldpunt(self.dashboard)
        dienst = self.dashboard._meldpunt_dienst
        self.assertIsNotNone(dienst)
        self.assertTrue(dienst.url.endswith("/meld"))
        self.assertIn(str(dienst.poort), MediaIngestDashboard._meldpunt_tekst(self.dashboard))
        MediaIngestDashboard._stop_meldpunt(self.dashboard)
        self.assertIsNone(self.dashboard._meldpunt_dienst)

    def test_melden_zonder_adres_waarschuwt_en_met_een_meldpunt_meldt_het_echt(self):
        MediaIngestDashboard._meld_nu(self.dashboard)
        self.assertTrue(any("meldadres" in w for w in self.dashboard.waarschuwingen),
                        self.dashboard.waarschuwingen)
        meldpunt = Meldpunt(MediaIngestDashboard._meldpunt_pad(self.dashboard), poort=0,
                            host="127.0.0.1").start()
        self.addCleanup(meldpunt.stop)
        self.settings.set("koffer_meld_adres", f"127.0.0.1:{meldpunt.poort}")
        MediaIngestDashboard._meld_nu(self.dashboard)
        regels = lees_meldpunt(MediaIngestDashboard._meldpunt_pad(self.dashboard))
        self.assertEqual(len(regels), 1)
        self.assertEqual(regels[0]["status"]["machine"], machine_naam())
        self.assertTrue(any("gemeld" in waarde for waarde in self.dashboard.status_var.waarden),
                        self.dashboard.status_var.waarden)


class KoffersInDeInstellingenTest(unittest.TestCase):
    def test_de_standaardlijst_is_leeg_en_de_poort_klopt(self):
        with tempfile.TemporaryDirectory() as tijdelijk:
            settings = SettingsStore(Path(tijdelijk) / "settings.json")
            self.assertEqual(settings.get("koffers"), "")
            self.assertEqual(settings.get("koffer_poort"), 8080)
            self.assertFalse(settings.get("koffer_dienst"))


class OverzichtFlightcaseTests(unittest.TestCase):
    """De flightcase hoort ook op het overzicht te staan, met de eerlijke gevallen erin."""

    def _tekst(self, eigen, regels):
        return MediaIngestDashboard._koffer_samenvatting_tekst(object(), eigen, regels)

    def test_de_koffers_staan_als_kaart_op_het_overzicht(self):
        from applicatie.dashboard_ui import OVERZICHTSKAARTEN

        sleutels = [kaart[0] for kaart in OVERZICHTSKAARTEN]
        self.assertIn("koffer", sleutels, "de flightcase hoort een kaart op het overzicht te hebben")
        self.assertEqual(len(sleutels), len(set(sleutels)), "een kaart staat er twee keer in")

    def test_zonder_berichten_zegt_het_scherm_dat(self):
        tekst = self._tekst("EIGEN STAND", [])
        self.assertIn("EIGEN STAND", tekst)
        self.assertIn("Nog geen koffer heeft zich bij het meldpunt gemeld", tekst)

    def test_een_vers_bericht_wordt_met_de_leeftijd_getoond(self):
        regels = [{"naam": "SET-02", "verouderd": False, "leeftijd_seconden": 12.0},
                  {"naam": "SET-03", "verouderd": False, "leeftijd_seconden": 200.0}]
        tekst = self._tekst("EIGEN STAND", regels)
        self.assertIn("2 koffer(s) gemeld", tekst)
        self.assertIn("waarvan 2 met een vers bericht", tekst)
        self.assertIn("3 minuten", tekst, "het oudste verse bericht hoort met zijn leeftijd erbij")

    def test_een_verouderd_bericht_heet_geen_vers_bericht(self):
        regels = [{"naam": "SET-02", "verouderd": True, "leeftijd_seconden": 7200.0}]
        tekst = self._tekst("EIGEN STAND", regels)
        self.assertIn("maar geen enkel bericht is vers", tekst)
        self.assertIn("2 uur", tekst, "de leeftijd van het nieuwste bericht hoort erbij")

    def test_een_bericht_zonder_tijdstip_telt_niet_als_vers(self):
        regels = [{"naam": "SET-02", "verouderd": True, "leeftijd_seconden": None}]
        tekst = self._tekst("EIGEN STAND", regels)
        self.assertIn("geen enkel bericht is vers", tekst)


class KofferLocatieOpHetSchermTest(unittest.TestCase):
    """De plaats van een koffer hoort op het scherm te staan, met de eerlijke gevallen erin.

    Wat dit toetst is de kern van de vraag "kun je ook zien waar de koffer staat": de plaats komt van
    de koffer zelf, en als die niets meldt mag er geen leeg vak staan dat als "hier" leest.
    """

    def _nep(self, locatie=None):
        """Een neponderzoek dat alleen de eigen locatie teruggeeft; meer heeft het scherm niet nodig."""
        class Nep:
            def _locatie(_zelf):
                return locatie or {}

        return Nep()

    def test_zonder_eigen_locatie_zegt_het_scherm_dat(self):
        tekst = MediaIngestDashboard._koffer_locatie_tekst(self._nep())
        self.assertIn("nog niet ingesteld", tekst)
        self.assertIn("statusbericht", tekst)

    def test_met_eigen_locatie_staat_de_plaats_er_met_de_coordinaten(self):
        eigen = maak_locatie(naam="Set 2", adres="Hilversum", lat=52.0907, lon=5.1214)
        tekst = MediaIngestDashboard._koffer_locatie_tekst(self._nep(eigen))
        self.assertIn("Locatie van deze koffer: Set 2, Hilversum", tekst)
        self.assertIn("52.0907", tekst)

    def test_een_koffer_die_niets_meldt_heet_niet_gemeld(self):
        regel = MediaIngestDashboard._koffer_locatie_regel(self._nep(), {"machine": "SET-04"})
        self.assertIn("Locatie: niet gemeld", regel)

    def test_een_koffer_met_plaats_krijgt_de_afstand_en_de_richting(self):
        eigen = maak_locatie(naam="Studio", lat=52.2300, lon=5.1700)
        regel = MediaIngestDashboard._koffer_locatie_regel(
            self._nep(eigen), {"machine": "SET-03", "locatie": {"naam": "Set 3", "lat": 52.3580, "lon": 4.9110}})
        self.assertIn("Set 3", regel)
        self.assertIn("km", regel)
        self.assertIn("noordwest", regel, "Amsterdam ligt noordwest van Hilversum")

    def test_een_koffer_met_plaats_zonder_coordinaten_zegt_dat_de_afstand_ontbreekt(self):
        eigen = maak_locatie(naam="Studio", lat=52.2300, lon=5.1700)
        regel = MediaIngestDashboard._koffer_locatie_regel(
            self._nep(eigen), {"machine": "SET-03", "locatie": {"naam": "Set 3"}})
        self.assertIn("Set 3", regel)
        self.assertIn("afstand niet vast te stellen", regel)

    def test_het_overzicht_noemt_waar_de_koffers_staan(self):
        regels = [
            {"naam": "SET-02", "verouderd": False, "leeftijd_seconden": 20,
             "status": {"machine": "SET-02", "locatie": {"naam": "Set 2", "adres": "Hilversum"}}},
            {"naam": "SET-04", "verouderd": False, "leeftijd_seconden": 30,
             "status": {"machine": "SET-04"}},
        ]
        tekst = MediaIngestDashboard._koffer_samenvatting_tekst(object(), "EIGEN", regels)
        self.assertIn("Waar ze staan", tekst)
        self.assertIn("SET-02 (Set 2, Hilversum)", tekst)
        self.assertNotIn("SET-04 (", tekst, "een koffer zonder plaats hoort er niet met een lege haak te staan")


class VerbindingTestenTest(unittest.TestCase):
    """De knop 'Verbinding testen' stuurt een echt proefbericht en toont de echte uitkomst.

    De waarde van deze knop zit erin dat hij niet liegt: het bericht gaat echt de deur uit en wat
    er terugkomt staat op het scherm, ook als het misgaat.
    """

    def setUp(self):
        self.tijdelijk = tempfile.TemporaryDirectory()
        self.map = Path(self.tijdelijk.name)
        self.settings = SettingsStore(self.map / "settings.json")
        self.settings.set("koffer_status_pad", str(self.map / "kofferstatus.json"))
        self.dashboard = NepDashboard(self.settings)

    def tearDown(self):
        self.tijdelijk.cleanup()

    def test_de_knop_en_de_weergave_staan_op_de_kaart(self):
        for naam in ("_test_koffer_verbinding", "_toon_verbindingstest", "_mag_koffer_doel",
                     "_meld_adres_invoer", "_meld_sleutel_invoer", "_koffer_doel_waarden"):
            self.assertTrue(callable(getattr(MediaIngestDashboard, naam, None)),
                            f"de flightcase-kaart mist {naam}")

    def test_zonder_website_waarschuwt_het_en_stuurt_niets(self):
        MediaIngestDashboard._test_koffer_verbinding(self.dashboard)
        self.assertTrue(any("website" in w.lower() for w in self.dashboard.waarschuwingen),
                        self.dashboard.waarschuwingen)
        self.assertIn("Nog geen website", self.dashboard.koffer_verbinding_tekst)

    def test_een_echt_proefbericht_komt_aan_en_noemt_de_url(self):
        meldpunt = Meldpunt(self.map / "meldpunt", poort=0, host="127.0.0.1").start()
        self.addCleanup(meldpunt.stop)
        self.settings.set("koffer_meld_adres", f"127.0.0.1:{meldpunt.poort}")
        MediaIngestDashboard._test_koffer_verbinding(self.dashboard)
        tekst = self.dashboard.koffer_verbinding_tekst
        self.assertIn("aangekomen", tekst)
        self.assertIn(str(meldpunt.poort), tekst)
        self.assertIn("/meld", tekst)
        regels = lees_meldpunt(self.map / "meldpunt")
        self.assertEqual(len(regels), 1, "het proefbericht hoort echt bij het meldpunt aan te komen")
        self.assertEqual(regels[0]["status"]["activiteit"], "proefmelding",
                         "het bericht hoort als proef herkenbaar te zijn")

    def test_een_onbereikbaar_doel_wordt_eerlijk_gemeld(self):
        self.settings.set("koffer_meld_adres", f"127.0.0.1:{_vrije_poort()}")
        MediaIngestDashboard._test_koffer_verbinding(self.dashboard)
        tekst = self.dashboard.koffer_verbinding_tekst
        self.assertIn("niet aangekomen", tekst)
        self.assertTrue(any("niet aangekomen" in w for w in self.dashboard.waarschuwingen),
                        self.dashboard.waarschuwingen)

    def test_een_geweigerd_bericht_noemt_de_code_en_de_reden(self):
        # Een meldpunt met een sleutel weigert een bericht zonder de juiste sleutel (code 403);
        # de knop hoort die code en de reden te tonen in plaats van een verzonnen succes.
        meldpunt = Meldpunt(self.map / "meldpunt-sleutel", poort=0, host="127.0.0.1",
                            sleutel="de-juiste-sleutel").start()
        self.addCleanup(meldpunt.stop)
        self.settings.set("koffer_meld_adres", f"127.0.0.1:{meldpunt.poort}")
        MediaIngestDashboard._test_koffer_verbinding(self.dashboard)
        tekst = self.dashboard.koffer_verbinding_tekst
        self.assertIn("403", tekst)
        self.assertIn("sleutel", tekst)

    def test_alleen_een_beheerder_mag_het_doel_zetten(self):
        self.assertTrue(MediaIngestDashboard._mag_koffer_doel(self.dashboard))
        for rol in ("operator", "controleur", "kijker"):
            self.dashboard.session = {"role": rol}
            self.assertFalse(MediaIngestDashboard._mag_koffer_doel(self.dashboard), rol)


if __name__ == "__main__":
    unittest.main()
