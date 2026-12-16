"""Tests voor groep F (250-boek 87-103): accounts, sleutels en beveiliging."""
from __future__ import annotations

import os
import tempfile
import unittest
import unittest.mock as mock
from datetime import datetime
from pathlib import Path

from applicatie import accounts
from applicatie import accounts_sleutels as sleutels
class SleutelhangerTest(unittest.TestCase):
    def setUp(self) -> None:
        self.map = Path(tempfile.mkdtemp())
        self.kluis = sleutels.Sleutelhangerkluis(self.map / "sleutelhangers.json")

    def test_uitgeven_en_aanmelden_met_de_pincode(self) -> None:
        uitgegeven = self.kluis.uitgeef("Tom", apparaat="usb-sleutel-1", pin="4821")
        self.assertEqual(uitgegeven["pin"], "4821")
        self.assertTrue(self.kluis.aanmelden(uitgegeven["id"], "4821"))
        self.assertFalse(self.kluis.aanmelden(uitgegeven["id"], "0000"))

    def test_te_veel_pogingen_blokkeert_de_sleutelhanger(self) -> None:
        uitgegeven = self.kluis.uitgeef("Tom", pin="4821")
        for _ in range(sleutels.PIN_POGINGEN):
            self.assertFalse(self.kluis.aanmelden(uitgegeven["id"], "9999"))
        with self.assertRaises(PermissionError):
            self.kluis.aanmelden(uitgegeven["id"], "4821")

    def test_ingetrokken_sleutelhanger_is_onbekend(self) -> None:
        uitgegeven = self.kluis.uitgeef("Tom", pin="4821")
        self.kluis.intrekken(uitgegeven["id"])
        with self.assertRaises(KeyError):
            self.kluis.aanmelden(uitgegeven["id"], "4821")

    def test_pincode_heeft_de_juiste_lengte_en_cijfers(self) -> None:
        code = sleutels.maak_pincode()
        self.assertEqual(len(code), sleutels.PIN_LENGTE)
        self.assertTrue(code.isdigit())


class SessiebeheerTest(unittest.TestCase):
    def setUp(self) -> None:
        self.map = Path(tempfile.mkdtemp())
        self.beheer = sleutels.Sessiebeheer(self.map / "sessies.json")

    def test_sessieoverzicht_toont_wie_aangemeld_is(self) -> None:
        self.beheer.start("Tom", "werkstation-a", nu=datetime(2026, 12, 14, 9, 0))
        actief = self.beheer.actief(nu=datetime(2026, 12, 14, 9, 5))
        self.assertEqual(len(actief), 1)
        self.assertEqual(actief[0]["machine"], "werkstation-a")
        overzicht = "\n".join(self.beheer.overzicht(nu=datetime(2026, 12, 14, 9, 5)))
        self.assertIn("Tom", overzicht)
        self.assertIn("actief", overzicht)

    def test_sessie_verloopt_na_de_time_out(self) -> None:
        self.beheer.start("Tom", "werkstation-a", nu=datetime(2026, 12, 14, 9, 0))
        self.assertEqual(self.beheer.actief(nu=datetime(2026, 12, 14, 9, 30)), [])
        self.beheer.raak_aan(self.beheer.actief(nu=datetime(2026, 12, 14, 9, 0))[0]["id"],
                             nu=datetime(2026, 12, 14, 9, 29))
        self.assertEqual(len(self.beheer.actief(nu=datetime(2026, 12, 14, 9, 30))), 1)

    def test_sessie_op_afstand_beeindigen(self) -> None:
        sessie = self.beheer.start("Tom", "werkstation-a", nu=datetime(2026, 12, 14, 9, 0))
        gesloten = self.beheer.beeindig(sessie["id"], door="Sanne",
                                        nu=datetime(2026, 12, 14, 9, 10))
        self.assertEqual(gesloten["gesloten"], "Tom")
        self.assertEqual(gesloten["door"], "Sanne")
        self.assertEqual(self.beheer.actief(nu=datetime(2026, 12, 14, 9, 11)), [])
        with self.assertRaises(KeyError):
            self.beheer.beeindig(sessie["id"])


class TijdvensterTest(unittest.TestCase):
    def test_binnen_het_venster_is_toegang_gegeven(self) -> None:
        uit = sleutels.binnen_tijdvenster(datetime(2026, 12, 14, 10, 0))
        self.assertTrue(uit["toegestaan"])
        self.assertIsNone(uit["volgende"])

    def test_buiten_het_venster_wordt_de_volgende_opening_genoemd(self) -> None:
        uit = sleutels.binnen_tijdvenster(datetime(2026, 12, 14, 22, 0))
        self.assertFalse(uit["toegestaan"])
        self.assertTrue(uit["volgende"].startswith("2026-12-15T08:00"))

    def test_op_een_niet_toegestane_dag_is_er_geen_toegang(self) -> None:
        uit = sleutels.binnen_tijdvenster(datetime(2026, 12, 19, 10, 0))  # zaterdag
        self.assertFalse(uit["toegestaan"])

    def test_een_omgekeerd_venster_wordt_geweigerd(self) -> None:
        with self.assertRaises(ValueError):
            sleutels.binnen_tijdvenster(datetime(2026, 12, 14, 10, 0), van="17:00", tot="08:00")


class RechtenPerMachineTest(unittest.TestCase):
    def test_dezelfde_rol_mag_op_de_ene_machine_meer_dan_op_de_andere(self) -> None:
        self.assertFalse(accounts.can("operator", accounts.SETTINGS_MANAGE))
        self.assertTrue(sleutels.mag_op_machine(
            "operator", "beheer-werkstation", accounts.SETTINGS_MANAGE))
        self.assertFalse(sleutels.mag_op_machine(
            "operator", "werkstation-a", accounts.SETTINGS_MANAGE))

    def test_een_machine_kan_een_recht_ook_intrekken(self) -> None:
        self.assertTrue(accounts.can("beheerder", accounts.SETTINGS_MANAGE))
        self.assertFalse(sleutels.mag_op_machine(
            "beheerder", "set-laptop", accounts.SETTINGS_MANAGE))

    def test_een_eigen_tabel_werkt_ook(self) -> None:
        tabel = {"mijn-machine": {"extra": (accounts.USERS_MANAGE,), "geweigerd": ()}}
        self.assertTrue(sleutels.mag_op_machine(
            "kijker", "mijn-machine", accounts.USERS_MANAGE, tabel=tabel))


class VergrendelingTest(unittest.TestCase):
    def test_vergrendelt_na_de_time_out(self) -> None:
        niets = sleutels.vergrendeld(datetime(2026, 12, 14, 9, 0),
                                     nu=datetime(2026, 12, 14, 9, 5))
        self.assertFalse(niets["vergrendeld"])
        self.assertEqual(niets["rest_minuten"], 10.0)
        wel = sleutels.vergrendeld(datetime(2026, 12, 14, 9, 0),
                                   nu=datetime(2026, 12, 14, 9, 20))
        self.assertTrue(wel["vergrendeld"])
        self.assertIn("Vergrendeld", wel["tekst"])

    def test_een_tijdstempel_als_tekst_wordt_ook_gelezen(self) -> None:
        uit = sleutels.vergrendeld("2026-12-14T09:00:00", nu=datetime(2026, 12, 14, 9, 20))
        self.assertTrue(uit["vergrendeld"])


class SleutelregisterTest(unittest.TestCase):
    def setUp(self) -> None:
        self.map = Path(tempfile.mkdtemp())
        self.register = sleutels.Sleutelregister(self.map / "licentieregister.json")

    def test_uitgegeven_sleutel_is_machinegebonden(self) -> None:
        record = self.register.uitgeef("werkstation-a", eigenaar="Werdens Media",
                                       nu=datetime(2026, 12, 14, 9, 0))
        self.assertTrue(sleutels.licentie_geldig(record["sleutel"], "werkstation-a"))
        self.assertFalse(sleutels.licentie_geldig(record["sleutel"], "werkstation-b"))
        self.assertEqual(len(self.register.actieve("werkstation-a")), 1)

    def test_intrekken_maakt_de_sleutel_ongeldig(self) -> None:
        record = self.register.uitgeef("werkstation-a")
        self.register.trek_in(record["sleutel"], reden="machine weg")
        self.assertFalse(self.register.toets(record["sleutel"])["geldig"])
        self.assertEqual(self.register.actieve("werkstation-a"), [])

    def test_licentie_overdragen_naar_een_vervangende_machine(self) -> None:
        oud = self.register.uitgeef("werkstation-a", eigenaar="Werdens Media")
        over = self.register.draag_over(oud["sleutel"], "werkstation-nieuw",
                                        wie="Tom", nu=datetime(2026, 12, 14, 10, 0))
        self.assertFalse(over["oud"]["actief"])
        self.assertEqual(over["nieuw"]["machine"], "werkstation-nieuw")
        self.assertTrue(sleutels.licentie_geldig(over["nieuw"]["sleutel"], "werkstation-nieuw"))
        with self.assertRaises(ValueError):
            self.register.draag_over(oud["sleutel"], "werkstation-nog-een")

    def test_machine_id_is_vast_en_uniek(self) -> None:
        self.assertEqual(sleutels.machine_id(bron="A"), sleutels.machine_id(bron="A"))
        self.assertNotEqual(sleutels.machine_id(bron="A"), sleutels.machine_id(bron="B"))


class BeveiligdeMapTest(unittest.TestCase):
    def test_de_gegevensmap_wordt_afgeschermd(self) -> None:
        doel = Path(tempfile.mkdtemp()) / "gegevens"
        uit = sleutels.beveilig_map(doel)
        self.assertTrue(uit["beveiligd"])
        if os.name == "nt":
            # Op Windows bestaan de POSIX-rechten (700) niet; daar zet icacls de erfenis uit
            # en geeft alleen de eigen gebruiker toegang. De functie meldt dat ook als modus,
            # in plaats van een cijfer dat daar niets betekent.
            self.assertEqual(uit["modus"], "icacls")
            self.assertEqual(uit["opdracht"][0], "icacls")
        else:
            self.assertTrue(uit["modus"].endswith("700"))
        self.assertTrue(sleutels.map_is_beveiligd(doel))

    def test_de_icacls_opdracht_is_wat_hij_hoort_te_zijn(self) -> None:
        """De opdracht die op Windows de rechten zet, is los te controleren."""
        opdracht = sleutels._icacls_opdracht(Path("D:/materiaal/gegevens"), "onderzoeker")
        self.assertEqual(opdracht[0], "icacls")
        self.assertIn("/inheritance:r", opdracht)
        self.assertIn("/grant:r", opdracht)
        self.assertIn("onderzoeker:(OI)(CI)F", opdracht)
        self.assertTrue(opdracht[1].endswith("gegevens"))

    def test_iedereen_in_de_rechten_betekent_niet_dicht(self) -> None:
        """Een groep die er nog bij kan betekent: niet afgeschermd. Dit mag nooit stil goed
        heten — het is precies de fout die deze optie moet voorkomen."""
        self.assertTrue(sleutels._rechten_zijn_dicht(
            "gegevens HERMES\\onderzoeker:(OI)(CI)(F)"))
        self.assertFalse(sleutels._rechten_zijn_dicht(
            "gegevens Iedereen:(OI)(CI)(F)"))
        self.assertFalse(sleutels._rechten_zijn_dicht(
            "gegevens BUILTIN\\Users:(OI)(CI)(R)"))
        # Administrators bevat de reeks 'Users' niet en is dus geen valse treffer.
        self.assertTrue(sleutels._rechten_zijn_dicht(
            "gegevens BUILTIN\\Administrators:(OI)(CI)(F)"))


class AccountbackupTest(unittest.TestCase):
    def setUp(self) -> None:
        self.map = Path(tempfile.mkdtemp())
        self.bron = self.map / "accounts.json"
        self.bron.write_text('{"users": [{"id": "1"}], "audit": []}', encoding="utf-8")

    def test_backup_maken_en_terugzetten(self) -> None:
        backup = sleutels.maak_accountbackup(self.bron, self.map / "kluis",
                                             nu=datetime(2026, 12, 14, 9, 0))
        self.assertEqual(backup["sha256"], backup["sha256"].lower())
        doel = self.map / "terug.json"
        uit = sleutels.herstel_accountbackup(backup["doel"], doel,
                                             verwachte_sha256=backup["sha256"])
        self.assertTrue(uit["teruggezet"])
        self.assertEqual(doel.read_text(encoding="utf-8"), self.bron.read_text(encoding="utf-8"))

    def test_een_verkeerde_controlesom_zet_niets_terug(self) -> None:
        backup = sleutels.maak_accountbackup(self.bron, self.map / "kluis")
        with self.assertRaises(ValueError):
            sleutels.herstel_accountbackup(backup["doel"], self.map / "terug.json",
                                           verwachte_sha256="0" * 64)


class NoodtoegangTest(unittest.TestCase):
    def setUp(self) -> None:
        self.map = Path(tempfile.mkdtemp())
        self.pad = self.map / "noodsleutel.json"

    def test_noodtoegang_genereren_en_toetsen(self) -> None:
        gemaakt = sleutels.genereer_noodtoegang(self.pad, nu=datetime(2026, 12, 14, 9, 0))
        self.assertTrue(sleutels.toets_noodtoegang(self.pad, gemaakt["sleutel"]))
        self.assertFalse(sleutels.toets_noodtoegang(self.pad, "verkeerd"))

    def test_zonder_bestand_geen_toegang(self) -> None:
        self.assertFalse(sleutels.toets_noodtoegang(self.map / "leeg.json", "x"))


class RolgeschiedenisTest(unittest.TestCase):
    def test_eigen_geschiedenis_bijhouden(self) -> None:
        log = sleutels.Rolgeschiedenis(self.map_log())
        log.noteer("Tom", "operator", "beheerder", wie="Sanne",
                   nu=datetime(2026, 12, 14, 9, 0))
        log.noteer("Lisa", "kijker", "operator", wie="Sanne",
                   nu=datetime(2026, 12, 15, 9, 0))
        self.assertEqual(len(log.regels()), 2)
        van_tom = log.regels("Tom")
        self.assertEqual(van_tom[0]["wie"], "Sanne")
        self.assertEqual(van_tom[0]["naar"], "beheerder")

    def test_rolgeschiedenis_uit_het_bestaande_logboek(self) -> None:
        regels = [
            {"actor": "Sanne", "action": "rol wijzigen", "target": "Tom → beheerder",
             "utc": "2026-12-14T09:00:00"},
            {"actor": "Sanne", "action": "wachtwoord opnieuw instellen", "target": "Tom",
             "utc": "2026-12-14T10:00:00"},
            {"actor": "Sanne", "action": "rol wijzigen", "target": "Lisa → operator",
             "utc": "2026-12-15T09:00:00"},
        ]
        uit = sleutels.rolgeschiedenis(regels)
        self.assertEqual(len(uit), 2)
        self.assertEqual(uit[0]["wie"], "Sanne")
        self.assertEqual(uit[0]["gebruiker"], "Tom")
        self.assertEqual(uit[0]["naar"], "beheerder")
        alleen_lisa = sleutels.rolgeschiedenis(regels, gebruiker="Lisa")
        self.assertEqual(alleen_lisa[0]["naar"], "operator")

    def map_log(self) -> Path:
        return Path(tempfile.mkdtemp()) / "rol.jsonl"


class OverzichtTest(unittest.TestCase):
    def test_beschrijf_toont_de_opties(self) -> None:
        tekst = sleutels.beschrijf()
        self.assertIn("Sleutelhanger of pincode", tekst)
        self.assertIn("licentie_voor_machine", tekst)
        self.assertIn(str(sleutels.PIN_LENGTE), tekst)
        self.assertEqual(len(sleutels.OPTIES), 13)


if __name__ == "__main__":
    unittest.main()
