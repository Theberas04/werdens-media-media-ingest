"""Toets op de kioskmodus: het venster vast op het hele scherm, zonder uitweg in de app.

De kioskmodus hoort bij de appliance: de pc in de flight case die alleen deze software doet.
Deze test raakt geen scherm aan — dat kan niet op een bouwserver zonder beeldscherm — maar
controleert wel de maat, de instellingen die op het venster worden gezet, en dat de maat opnieuw
wordt opgelegd als de app zelf zijn eigen maat zet.

LET OP: de test gebruikt een nagemaakt venster (geen echt Tk-venster), zodat de test ook op een
machine zonder scherm groen is. Dat de kiosk op een echt scherm het hele scherm vult, is apart
met een schermafdruk gecontroleerd.
"""
from __future__ import annotations

import sys
import unittest
from pathlib import Path

WORTEL = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(WORTEL))
sys.path.insert(0, str(WORTEL / "tools"))

try:
    import main_gui  # noqa: E402
except ImportError as fout:  # bijvoorbeeld een machine zonder tkinter
    # Geen fout maar een eerlijke overslag: op zo'n machine is de kioskmodus niet te toetsen, en
    # in de pijplijn (waar tkinter wél staat) draaien deze toetsen gewoon.
    raise unittest.SkipTest(f"main_gui is hier niet te laden: {fout}") from fout


class _NepVenster:
    """Een venster dat bijhoudt wat ertegen gezegd wordt.

    ``huidige`` is de maat die nu op het venster staat; die begint zoals de app hem zet
    (het aanmeldscherm gebruikt 900 bij 620), zodat de kiosk die moet overschrijven.
    """

    def __init__(self, breedte: int = 1366, hoogte: int = 768, huidige: str = "900x620") -> None:
        self.breedte = breedte
        self.hoogte = hoogte
        self.huidige = huidige
        self.maten: list[str] = []
        self.instellingen: list[tuple[str, object]] = []
        self.omlijsting: bool | None = None
        self.gefocust = False
        self.gebonden: dict[str, object] = {}
        self.titel = ""

    def winfo_screenwidth(self) -> int:
        return self.breedte

    def winfo_screenheight(self) -> int:
        return self.hoogte

    def geometry(self, maat: str | None = None) -> str:
        if maat is not None:
            self.maten.append(maat)
            self.huidige = maat
        return self.huidige

    def attributes(self, naam: str, waarde: object = None) -> None:
        self.instellingen.append((naam, waarde))

    def overrideredirect(self, aan: bool | None = None) -> None:
        self.omlijsting = aan

    def focus_force(self) -> None:
        self.gefocust = True

    def bind(self, reeks: str, functie) -> None:
        self.gebonden[reeks] = functie

    def title(self, tekst: str) -> None:
        self.titel = tekst

    def mainloop(self) -> None:
        return None


class KioskMaatTest(unittest.TestCase):
    """De maat van het venster in kioskmodus."""

    def test_hele_scherm_linksboven(self):
        self.assertEqual(main_gui.kiosk_geometrie(1920, 1080), "1920x1080+0+0")

    def test_onbruikbare_maat_valt_terug(self):
        for breedte, hoogte in ((0, 0), (-1, 100), (100, 0)):
            with self.subTest(breedte=breedte, hoogte=hoogte):
                self.assertEqual(main_gui.kiosk_geometrie(breedte, hoogte), "1024x768+0+0")

    def test_geen_getal_valt_terug(self):
        self.assertEqual(main_gui.kiosk_geometrie(None, "breed"), "1024x768+0+0")


class KioskVensterTest(unittest.TestCase):
    """Wat er op het venster wordt gezet."""

    def test_venster_vult_het_scherm_en_heeft_geen_omlijsting(self):
        venster = _NepVenster(1280, 800)
        main_gui.zet_kiosk(venster)
        self.assertEqual(venster.maten, ["1280x800+0+0"], "de maat van de app moet overschreven worden")
        self.assertEqual(venster.omlijsting, True, "zonder omlijsting is er geen afsluitknop")
        self.assertIn(("-fullscreen", True), venster.instellingen)
        self.assertIn(("-topmost", True), venster.instellingen)
        self.assertTrue(venster.gefocust)

    def test_de_app_zet_zijn_eigen_maat_en_de_kiosk_herstelt_die(self):
        """Het aanmeldscherm zet 900 bij 620 en het dashboard een maat in het midden."""
        venster = _NepVenster(1280, 800)
        main_gui.zet_kiosk(venster)
        self.assertIn("<Configure>", venster.gebonden)
        for eigen_maat in ("900x620", "980x700+150+160"):
            with self.subTest(eigen_maat=eigen_maat):
                venster.huidige = eigen_maat                # de app zet zijn eigen maat
                venster.gebonden["<Configure>"]()            # het venster wordt opnieuw ingericht
                self.assertEqual(venster.huidige, "1280x800+0+0")

    def test_als_de_maat_al_klopt_gebeurt_er_niets(self):
        """Geen herhaling: zodra de maat klopt, wordt er niet nog eens gezet."""
        venster = _NepVenster(1280, 800)
        main_gui.zet_kiosk(venster)
        voor = len(venster.maten)
        for _ in range(3):
            venster.gebonden["<Configure>"]()
        self.assertEqual(len(venster.maten), voor)

    def test_een_weigerend_venster_stopt_de_start_niet(self):
        """Zonder de nodige vensterfuncties gaat de app door; een halve kiosk is beter dan niets."""
        class Weiger(_NepVenster):
            def geometry(self, maat=None):
                raise main_gui.tk.TclError("niet ondersteund")

        venster = Weiger()
        main_gui.zet_kiosk(venster)          # mag niet opwerpen
        self.assertEqual(venster.huidige, "900x620", "de maat bleef zoals de app hem zette")
        self.assertEqual(venster.omlijsting, True, "de rest van de kiosk gaat wel door")


class StartOpdrachtTest(unittest.TestCase):
    """De startopdracht van de app."""

    def setUp(self):
        self.origineel_tk = main_gui.tk.Tk
        self.origineel_app = main_gui.App

    def tearDown(self):
        main_gui.tk.Tk = self.origineel_tk
        main_gui.App = self.origineel_app

    def _start(self, argumenten: list[str]):
        gemaakt: dict[str, object] = {}

        def nep_tk():
            gemaakt["venster"] = _NepVenster()
            return gemaakt["venster"]

        class NepApp:
            def __init__(self, root):
                gemaakt["app_gestart"] = True

            def start(self):
                return None

        main_gui.tk.Tk = nep_tk
        main_gui.App = NepApp
        uitkomst = main_gui.main(argumenten)
        return uitkomst, gemaakt

    def test_zonder_kiosk_blijft_het_venster_gewoon(self):
        uitkomst, gemaakt = self._start([])
        self.assertEqual(uitkomst, 0)
        self.assertTrue(gemaakt["app_gestart"])
        self.assertEqual(gemaakt["venster"].maten, [], "geen kiosk betekent geen vaste maat")
        self.assertIsNone(gemaakt["venster"].omlijsting)

    def test_met_kiosk_wordt_het_venster_vastgezet(self):
        uitkomst, gemaakt = self._start(["--kiosk"])
        self.assertEqual(uitkomst, 0)
        self.assertEqual(gemaakt["venster"].maten, ["1366x768+0+0"])
        self.assertTrue(gemaakt["venster"].gefocust)

    def test_onbekende_argumenten_geven_geen_fout(self):
        uitkomst, gemaakt = self._start(["--iets-anders"])
        self.assertEqual(uitkomst, 0)
        self.assertTrue(gemaakt["app_gestart"])
        self.assertEqual(gemaakt["venster"].maten, [])


if __name__ == "__main__":
    unittest.main()
