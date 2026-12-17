import ast
import unittest
from pathlib import Path

from applicatie import dashboard_ui
from applicatie.accounts import allowed_views
from applicatie.dashboard_ui import VIEWS, MediaIngestDashboard


def _venstergebruik_in_lambda(bron: str, methode: str) -> list[str]:
    """Zoek tkinter-aanroepen (iets van self ... .get()) binnen een lambda in een methode."""
    boom = ast.parse(bron)
    for knoop in ast.walk(boom):
        if isinstance(knoop, (ast.FunctionDef, ast.AsyncFunctionDef)) and knoop.name == methode:
            gevonden = []
            for deel in ast.walk(knoop):
                if not isinstance(deel, ast.Lambda):
                    continue
                for aanroep in ast.walk(deel):
                    if (isinstance(aanroep, ast.Call) and isinstance(aanroep.func, ast.Attribute)
                            and aanroep.func.attr == "get"
                            and isinstance(aanroep.func.value, ast.Attribute)
                            and isinstance(aanroep.func.value.value, ast.Name)
                            and aanroep.func.value.value.id == "self"):
                        gevonden.append(ast.unparse(aanroep))
                    if (isinstance(aanroep, ast.Call) and isinstance(aanroep.func, ast.Attribute)
                            and aanroep.func.attr == "get"
                            and isinstance(aanroep.func.value, ast.Subscript)
                            and isinstance(aanroep.func.value.value, ast.Attribute)
                            and isinstance(aanroep.func.value.value.value, ast.Name)
                            and aanroep.func.value.value.value.id == "self"):
                        gevonden.append(ast.unparse(aanroep))
            return gevonden
    raise AssertionError(f"methode {methode} niet gevonden")


class DashboardContractTests(unittest.TestCase):
    def test_werktaken_lezen_geen_venster_in_de_werkdraad(self):
        """Een lamdba loopt in een werkdraad; tkinter mag daar niet aangeraakt worden."""
        bron = (Path(__file__).resolve().parents[1] / "applicatie/dashboard_ui.py").read_text(encoding="utf-8")
        for methode in ("_start_ingest", "_start_ruimteprognose", "_queue_after_ingest"):
            self.assertEqual(_venstergebruik_in_lambda(bron, methode), [], methode)

    def test_ingestscherm_heeft_robuustheidsbediening(self):
        for naam in ("_start_ruimteprognose", "_toggle_pauze", "_stop_ingest", "_tempo_tekst"):
            self.assertTrue(callable(getattr(MediaIngestDashboard, naam, None)),
                            f"het dashboard mist {naam}")
        self.assertTrue(callable(getattr(dashboard_ui, "_grootte", None)))

    def test_dashboard_exposes_alle_schermen(self):
        names = dict(VIEWS)
        self.assertEqual(set(names), {"overview", "ingest", "verify", "onedrive", "koffer",
                                      "documents", "settings", "users", "audit"})
        self.assertEqual(names["ingest"], "Nieuwe ingest")
        self.assertEqual(names["verify"], "Kopie controleren")
        self.assertEqual(names["onedrive"], "OneDrive")
        self.assertEqual(names["koffer"], "Koffers")
        self.assertEqual(names["users"], "Gebruikers")
        self.assertEqual(names["settings"], "Instellingen")
        self.assertEqual(names["audit"], "Logboek")
        self.assertEqual(len(VIEWS), len(names))

    def test_elke_rol_ziet_alleen_toegestane_schermen(self):
        zichtbaar = {rol: [view for view, _ in VIEWS if view in allowed_views(rol)]
                     for rol in ("beheerder", "operator", "controleur", "kijker")}
        self.assertEqual(len(zichtbaar["beheerder"]), len(VIEWS))
        self.assertEqual(zichtbaar["operator"],
                         ["overview", "ingest", "verify", "onedrive", "koffer", "documents"])
        self.assertEqual(zichtbaar["controleur"], ["overview", "verify", "koffer", "documents"])
        self.assertEqual(zichtbaar["kijker"], ["overview", "koffer", "documents"])
        for rol in ("operator", "controleur", "kijker"):
            self.assertNotIn("users", zichtbaar[rol])
            self.assertNotIn("settings", zichtbaar[rol])
            self.assertNotIn("audit", zichtbaar[rol])


if __name__ == "__main__":
    unittest.main()


# Namen die alleen in het scherm bestaan en daar omgerekend worden naar een echte instelling.
# buffer_mb is het veld in megabytes; de instelling heet buffer_bytes, dus het scherm rekent om.
SCHERM_EIGEN_NAMEN = {"buffer_mb"}


def _sleutels_van_dictletterlijke(boom: ast.AST, naam: str) -> set[str]:
    """De sleutels van het dict-letterlijke dat aan self.<naam> is toegewezen."""
    for knoop in ast.walk(boom):
        if isinstance(knoop, ast.Assign) and isinstance(knoop.targets[0], ast.Attribute):
            if knoop.targets[0].attr == naam and isinstance(knoop.value, ast.Dict):
                return {s.value for s in knoop.value.keys if isinstance(s, ast.Constant)}
    raise AssertionError(f"self.{naam} niet gevonden in dashboard_ui.py")


def _gevraagde_sleutels(boom: ast.AST, methode: str, veld: str) -> set[str]:
    """Elke self.<veld>["sleutel"] binnen één methode."""
    functie = next((n for n in ast.walk(boom)
                    if isinstance(n, ast.FunctionDef) and n.name == methode), None)
    if functie is None:
        raise AssertionError(f"methode {methode} niet gevonden")
    uit = set()
    for knoop in ast.walk(functie):
        if (isinstance(knoop, ast.Subscript) and isinstance(knoop.slice, ast.Constant)
                and isinstance(knoop.value, ast.Attribute) and knoop.value.attr == veld):
            uit.add(knoop.slice.value)
    return uit


class InstellingenContractTests(unittest.TestCase):
    """Het instellingenscherm is op de host niet te renderen (geen tkinter), dus toetsen we de
    broncode: elke sleutel die het scherm opvraagt moet bestaan, en elke sleutel moet een echte
    instelling zijn. Zonder deze test kwam een KeyError pas in de schermafdrukstap op Windows naar
    boven, en die stap staat op 'continue-on-error' — dan lijkt de pijplijn groen terwijl het
    instellingenscherm niet meer opent."""

    @classmethod
    def setUpClass(cls):
        cls.bron = (Path(__file__).resolve().parents[1] / "applicatie/dashboard_ui.py").read_text(
            encoding="utf-8")
        cls.boom = ast.parse(cls.bron)

    def test_elke_gevraagde_instelling_is_gedefinieerd(self):
        gedefinieerd = _sleutels_van_dictletterlijke(self.boom, "instelling_vars")
        gedefinieerd |= _sleutels_van_dictletterlijke(self.boom, "instelling_checks")
        gevraagd = _gevraagde_sleutels(self.boom, "_render_settings", "instelling_vars")
        gevraagd |= _gevraagde_sleutels(self.boom, "_render_settings", "instelling_checks")
        ontbreekt = sorted(gevraagd - gedefinieerd)
        self.assertEqual(ontbreekt, [], f"het scherm vraagt instellingen die niet bestaan: {ontbreekt}")

    def test_elke_gevraagde_checkbox_heeft_een_variabele(self):
        checks = _sleutels_van_dictletterlijke(self.boom, "instelling_checks")
        gevraagd = _gevraagde_sleutels(self.boom, "_render_settings", "instelling_checks")
        self.assertEqual(sorted(gevraagd - checks), [],
                         "een checkbox in de lijst heeft geen BooleanVar")

    def test_elke_bewaarde_instelling_bestaat_echt(self):
        from applicatie import app_settings
        bewaard = _gevraagde_sleutels(self.boom, "_bewaar_instellingen", "instelling_vars")
        bewaard |= _gevraagde_sleutels(self.boom, "_bewaar_instellingen", "instelling_checks")
        onbekend = sorted(bewaard - set(app_settings.DEFAULTS) - SCHERM_EIGEN_NAMEN)
        self.assertEqual(onbekend, [],
                         f"deze instellingen worden bewaard maar bestaan niet: {onbekend}")

    def test_de_gedefinieerde_variabelen_staan_ook_in_de_instellingen(self):
        from applicatie import app_settings
        gedefinieerd = _sleutels_van_dictletterlijke(self.boom, "instelling_vars")
        gedefinieerd |= _sleutels_van_dictletterlijke(self.boom, "instelling_checks")
        onbekend = sorted(gedefinieerd - set(app_settings.DEFAULTS) - SCHERM_EIGEN_NAMEN)
        self.assertEqual(onbekend, [], f"venstervariabelen zonder instelling: {onbekend}")
