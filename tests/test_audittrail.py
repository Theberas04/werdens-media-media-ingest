"""Tests voor het logboek en de audittrail (3000-boek 2081-2100).

Er wordt met echte tijdelijke bestanden gewerkt (``tempfile``): een logboek wordt
gevuld, teruggelezen en opzettelijk beschadigd om te bewijzen dat een gewijzigde
regel wordt opgemerkt. Van elke functie komt zowel het goede geval als het
ontbrekende of gewijzigde geval aan bod. De externe logserver wordt met een
nepopener nagebootst, zonder echt netwerkverkeer.
"""
from __future__ import annotations

import json
import os
import tempfile
import unittest
from datetime import datetime, timedelta, timezone
from pathlib import Path

from applicatie import audittrail as at
from applicatie.accounts import AccountsStore


class NepAntwoord:
    """Doet zich voor als het antwoord van urlopen."""

    def __init__(self, status: int, lichaam: str = "{}"):
        self.status = status
        self._lichaam = lichaam.encode("utf-8")

    def read(self) -> bytes:
        return self._lichaam

    def __enter__(self):
        return self

    def __exit__(self, *uitzondering):
        return False


def opener_met(status: int, vastgelegd: list | None = None):
    """Een nepopener die het verzoek vastlegt en een antwoord met de gegeven status geeft."""

    def opener(verzoek, timeout=None):
        if vastgelegd is not None:
            vastgelegd.append(verzoek)
        return NepAntwoord(status)

    return opener


def opener_die_faalt():
    """Een nepopener die weigert, alsof de server onbereikbaar is."""

    def opener(verzoek, timeout=None):
        raise OSError("server onbereikbaar")

    return opener


class Basistest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.map = Path(self.tmp.name)
        self.pad = self.map / "audittrail.jsonl"

    def tearDown(self):
        self.tmp.cleanup()

    def vul_logboek(self, aantal: int = 3) -> at.Logboek:
        logboek = at.Logboek(self.pad)
        for i in range(aantal):
            logboek.schrijf(f"Gebruiker {i}", "ingest", rol="operator",
                            machine="KOFFER-01", target="CAM-A-00%d" % i, result="ok")
        return logboek


class KettingTest(Basistest):
    def test_goede_ketting_wordt_goedgekeurd(self):
        logboek = self.vul_logboek(3)
        oordeel = logboek.controleer()
        self.assertTrue(oordeel["ok"])
        self.assertEqual(oordeel["verzegeld"], 3)
        self.assertEqual(oordeel["ongezegeld"], 0)

    def test_gewijzigde_regel_wordt_opgemerkt(self):
        self.vul_logboek(3)
        regels = self.pad.read_text(encoding="utf-8").splitlines()
        # De gebruiker van de tweede regel wordt met de hand veranderd.
        gegeven = json.loads(regels[1])
        gegeven["actor"] = "Iemand Anders"
        regels[1] = json.dumps(gegeven, ensure_ascii=False, sort_keys=True)
        self.pad.write_text("\n".join(regels) + "\n", encoding="utf-8")
        oordeel = at.controleer_ketting(at.lees_regels(self.pad))
        self.assertFalse(oordeel["ok"])
        self.assertEqual(oordeel["regel"], 2)
        self.assertIn("gewijzigd", oordeel["reden"])

    def test_gewijzigde_rol_wordt_opgemerkt(self):
        # De rol zit in het uitgebreide zegel; ook die wijziging moet opvallen.
        self.vul_logboek(2)
        regels = self.pad.read_text(encoding="utf-8").splitlines()
        gegeven = json.loads(regels[0])
        gegeven["rol"] = "beheerder"
        regels[0] = json.dumps(gegeven, ensure_ascii=False, sort_keys=True)
        self.pad.write_text("\n".join(regels) + "\n", encoding="utf-8")
        oordeel = at.controleer_ketting(at.lees_regels(self.pad))
        self.assertFalse(oordeel["ok"])

    def test_ontbrekende_regel_verbreekt_de_ketting(self):
        self.vul_logboek(3)
        regels = self.pad.read_text(encoding="utf-8").splitlines()
        # De middelste regel wordt weggehaald.
        del regels[1]
        self.pad.write_text("\n".join(regels) + "\n", encoding="utf-8")
        oordeel = at.controleer_ketting(at.lees_regels(self.pad))
        self.assertFalse(oordeel["ok"])

    def test_ontbrekend_bestand_geeft_geen_regels(self):
        self.assertEqual(at.lees_regels(self.pad), [])
        self.assertTrue(at.Logboek(self.pad).controleer()["ok"])

    def test_regels_uit_accounts_store(self):
        store = AccountsStore.load(self.map / "accounts.json")
        store.setup_admin("Tom Werdens", "Beheer-Wachtwoord-1")
        store._log("Tom Werdens", "ingest", "CAM-A-001", "ok")
        regels = at.regels_uit_accounts_store(store)
        # setup_admin schrijft zelf ook een regel (gebruiker aanmaken), dus twee.
        self.assertEqual(len(regels), 2)
        self.assertEqual(regels[-1]["actor"], "Tom Werdens")
        self.assertEqual(regels[-1]["action"], "ingest")
        # De zegels van accounts blijven die van accounts; er wordt niets verzonnen.
        self.assertTrue(regels[-1]["zegel"])


class TijdstempelTest(Basistest):
    def test_tijdstempel_wordt_vastgelegd(self):
        uit = at.tijdstempel_bij_handeling("Sanne", "ingest", pad=self.pad, rol="operator")
        self.assertEqual(uit["status"], "vastgelegd")
        self.assertFalse(uit["klok_terug"])
        self.assertTrue(uit["regel"]["utc"].startswith("20"))

    def test_klok_die_teruggaat_wordt_gemeld(self):
        eerste = datetime(2026, 5, 1, 12, 0, tzinfo=timezone.utc)
        at.tijdstempel_bij_handeling("Sanne", "ingest", pad=self.pad, nu=eerste)
        uit = at.tijdstempel_bij_handeling("Sanne", "controle", pad=self.pad,
                                           nu=eerste - timedelta(hours=2))
        self.assertTrue(uit["klok_terug"])
        self.assertIn("achteruit", uit["reden"])


class GebruikersnaamTest(Basistest):
    def test_rol_en_machine_in_weergave(self):
        uit = at.gebruikersnaam_in_logboek("Sanne", "ingest", rol="operator",
                                           machine="KOFFER-01", pad=self.pad)
        self.assertEqual(uit["rol_label"], "Operator")
        self.assertIn("Operator", uit["weergave"])
        self.assertIn("KOFFER-01", uit["weergave"])

    def test_zonder_rol_wordt_dat_gemeld(self):
        uit = at.gebruikersnaam_in_logboek("Sanne", "ingest", pad=self.pad)
        self.assertEqual(uit["rol_label"], "")
        self.assertIn("ontbreken", uit["reden"])


class ServerTest(Basistest):
    def test_regel_verzenden_naar_logserver(self):
        vastgelegd = []
        uit = at.onveranderlijk_logboek_server("Sanne", "ingest", adres="http://log.example/regel",
                                               opener=opener_met(200, vastgelegd))
        self.assertEqual(uit["status"], "verzonden")
        self.assertEqual(len(vastgelegd), 1)
        self.assertTrue(uit["controlesom"])

    def test_server_onbereikbaar_wordt_gemeld(self):
        uit = at.onveranderlijk_logboek_server("Sanne", "ingest", adres="http://log.example/regel",
                                               opener=opener_die_faalt())
        self.assertEqual(uit["status"], "mislukt")
        self.assertIn("logserver", uit["reden"])

    def test_geen_adres_is_een_fout(self):
        uit = at.onveranderlijk_logboek_server("Sanne", "ingest", adres="", opener=opener_met(200))
        self.assertEqual(uit["status"], "mislukt")

    def test_externe_kopie_stuurt_nieuwe_regels(self):
        self.vul_logboek(2)
        vastgelegd = []
        uit = at.logboek_externe_server(adres="http://log.example/kopie", pad=self.pad,
                                        opener=opener_met(200, vastgelegd))
        self.assertEqual(uit["status"], "verzonden")
        self.assertEqual(uit["aantal"], 2)
        self.assertEqual(len(vastgelegd), 1)

    def test_externe_kopie_bij_zonder_nieuwe_regels(self):
        self.vul_logboek(2)
        uit = at.logboek_externe_server(adres="http://log.example/kopie", pad=self.pad,
                                        sinds_nummer=2, opener=opener_met(200))
        self.assertEqual(uit["status"], "bij")
        self.assertEqual(uit["aantal"], 0)


class DraaidagTest(Basistest):
    def test_groeperen_per_draaidag_en_wegschrijven(self):
        logboek = at.Logboek(self.pad)
        logboek.schrijf("Sanne", "ingest", nu=datetime(2026, 5, 1, 9, 0, tzinfo=timezone.utc))
        logboek.schrijf("Sanne", "ingest", nu=datetime(2026, 5, 1, 17, 0, tzinfo=timezone.utc))
        logboek.schrijf("Sanne", "ingest", nu=datetime(2026, 5, 2, 9, 0, tzinfo=timezone.utc))
        uit = at.logboek_per_draaidag(pad=self.pad, uitvoermap=self.map / "dagen")
        self.assertEqual(uit["status"], "gegroepeerd")
        self.assertEqual(uit["aantal_dagen"], 2)
        self.assertEqual(uit["dagen"]["2026-05-01"], 2)
        self.assertTrue((self.map / "dagen" / "audittrail-2026-05-02.jsonl").is_file())

    def test_leeg_logboek_wordt_gemeld(self):
        uit = at.logboek_per_draaidag(pad=self.pad)
        self.assertEqual(uit["status"], "leeg")


class FilterenZoekenTest(Basistest):
    def _gevuld(self) -> at.Logboek:
        logboek = at.Logboek(self.pad)
        logboek.schrijf("Sanne", "ingest", target="CAM-A-001",
                        nu=datetime(2026, 5, 1, 9, 0, tzinfo=timezone.utc))
        logboek.schrijf("Tom", "controle", target="CAM-B-002",
                        nu=datetime(2026, 5, 2, 9, 0, tzinfo=timezone.utc))
        return logboek

    def test_filteren_op_actor_en_gebeurtenis(self):
        self._gevuld()
        self.assertEqual(at.filteren_op_gebeurtenis(pad=self.pad, actor="sanne")["aantal"], 1)
        self.assertEqual(at.filteren_op_gebeurtenis(pad=self.pad, gebeurtenis="controle")["aantal"], 1)

    def test_filteren_op_tijdvak_en_kaart(self):
        self._gevuld()
        uit = at.filteren_op_gebeurtenis(pad=self.pad, kaart="CAM-A", vanaf="2026-05-01", tot="2026-05-01")
        self.assertEqual(uit["aantal"], 1)

    def test_filter_zonder_treffers_is_leeg(self):
        self._gevuld()
        self.assertEqual(at.filteren_op_gebeurtenis(pad=self.pad, actor="niemand")["status"], "leeg")

    def test_doorzoeken_op_kaartnummer(self):
        self._gevuld()
        uit = at.logboek_doorzoeken("CAM-B-002", pad=self.pad)
        self.assertEqual(uit["aantal"], 1)

    def test_doorzoeken_op_tijdstip(self):
        self._gevuld()
        self.assertEqual(at.logboek_doorzoeken("2026-05-02", pad=self.pad)["aantal"], 1)

    def test_doorzoeken_zonder_treffer(self):
        self._gevuld()
        self.assertEqual(at.logboek_doorzoeken("bestaat-niet", pad=self.pad)["status"], "leeg")


class ExportAfdrukTest(Basistest):
    def test_csv_export_met_kop_en_regels(self):
        self.vul_logboek(2)
        doel = self.map / "logboek.csv"
        uit = at.logboek_exporteren_csv(doel, pad=self.pad)
        self.assertEqual(uit["status"], "geschreven")
        regels = doel.read_text(encoding="utf-8").splitlines()
        self.assertTrue(regels[0].startswith("nummer,utc,actor"))
        self.assertEqual(len(regels), 3)

    def test_csv_leeg_geval(self):
        uit = at.logboek_exporteren_csv(self.map / "leeg.csv", pad=self.pad)
        self.assertEqual(uit["status"], "leeg")

    def test_afdruk_bevat_alle_regels(self):
        self.vul_logboek(3)
        doel = self.map / "afdruk.txt"
        uit = at.afdruk_van_logboek(doel, pad=self.pad)
        self.assertEqual(uit["aantal"], 3)
        self.assertIn("AFDRUK", doel.read_text(encoding="utf-8"))


class AuditspoorLeveringTest(Basistest):
    def test_auditspoor_van_een_kaart(self):
        logboek = at.Logboek(self.pad)
        logboek.schrijf("Sanne", "ingest", target="CAM-A-001")
        logboek.schrijf("Tom", "controle", target="CAM-A-001")
        logboek.schrijf("Sanne", "ingest", target="CAM-B-002")
        uit = at.auditspoor_van_inname("CAM-A-001", pad=self.pad)
        self.assertEqual(uit["status"], "compleet")
        self.assertEqual(len(uit["stappen"]), 2)

    def test_auditspoor_zonder_regels(self):
        uit = at.auditspoor_van_inname("CAM-X", pad=self.pad)
        self.assertEqual(uit["status"], "leeg")

    def test_auditspoor_eist_een_kaart(self):
        with self.assertRaises(at.AudittrailFout):
            at.auditspoor_van_inname("", pad=self.pad)

    def test_logboek_bij_levering_met_kop(self):
        self.vul_logboek(2)
        doel = self.map / "levering.txt"
        uit = at.logboek_bij_levering(doel, pad=self.pad, klant="Omroep X", project="Docu")
        self.assertEqual(uit["status"], "bijgevoegd")
        tekst = doel.read_text(encoding="utf-8")
        self.assertIn("Omroep X", tekst)
        self.assertIn("zegelketting: in orde", tekst)


class WijzigingenTest(Basistest):
    def test_instelling_wijzigen_vastgelegd(self):
        uit = at.instellingenwijziging_loggen("kleurruimte", "rec709", "rec2020",
                                              actor="Tom", pad=self.pad)
        self.assertEqual(uit["status"], "vastgelegd")
        self.assertIn("rec709 → rec2020", uit["regel"]["detail"])

    def test_instelling_zonder_wijziging_wordt_niet_gelogd(self):
        uit = at.instellingenwijziging_loggen("kleurruimte", "rec709", "rec709",
                                              actor="Tom", pad=self.pad)
        self.assertEqual(uit["status"], "ongewijzigd")
        self.assertEqual(at.lees_regels(self.pad), [])

    def test_verwijdering_vastgelegd(self):
        uit = at.verwijdering_vastleggen("CAM-A-001.mov", actor="Tom", route="prullenbak",
                                         pad=self.pad)
        self.assertEqual(uit["status"], "vastgelegd")
        self.assertEqual(uit["regel"]["action"], "bestand verwijderen")
        self.assertIn("prullenbak", uit["regel"]["detail"])


class AanmeldTest(Basistest):
    def test_aanmeldpoging_naar_apart_bestand(self):
        pad = self.map / "aanmeldpogingen.jsonl"
        uit = at.aanmeldpoging_registreren("Sanne", False, machine="KOFFER-01", pad=pad)
        self.assertTrue(pad.is_file())
        self.assertEqual(uit["regel"]["result"], "mislukt")
        self.assertEqual(uit["regel"]["machine"], "KOFFER-01")

    def test_aanmeldbestand_is_beschermd_op_posix(self):
        pad = self.map / "aanmeldpogingen.jsonl"
        at.aanmeldpoging_registreren("Sanne", True, pad=pad)
        if os.name != "nt":
            modus = oct(pad.stat().st_mode & 0o777)
            self.assertEqual(modus, "0o600")


class CustodyOndertekenTest(Basistest):
    def test_keten_van_bewaring_opgebouwd(self):
        logboek = at.Logboek(self.pad)
        logboek.schrijf("Sanne", "kaart aangesloten", target="CAM-A-001", rol="operator")
        logboek.schrijf("Sanne", "kopieert", target="CAM-A-001", rol="operator")
        logboek.schrijf("Tom", "vrijgegeven", target="CAM-A-001", rol="beheerder")
        uit = at.chain_of_custody("CAM-A-001", pad=self.pad)
        self.assertEqual(uit["status"], "compleet")
        self.assertTrue(uit["ongebroken"])
        self.assertEqual(len(uit["schakels"]), 3)

    def test_keten_zonder_schakels(self):
        uit = at.chain_of_custody("CAM-X", pad=self.pad)
        self.assertEqual(uit["status"], "onbekend")

    def test_ondertekenen_met_en_zonder_sleutel(self):
        self.vul_logboek(2)
        zonder = at.logboek_ondertekenen(actor="Tom", pad=self.pad, sleutel="",
                                         tekenmap=self.map)
        met = at.logboek_ondertekenen(actor="Tom", pad=self.pad, sleutel="geheim",
                                      tekenmap=self.map)
        self.assertEqual(zonder["status"], "ondertekend")
        self.assertTrue(zonder["handtekening"])
        self.assertNotEqual(zonder["handtekening"], met["handtekening"])
        self.assertIn("hmac", met["soort"])

    def test_ondertekenen_zonder_regels_wordt_gemeld(self):
        uit = at.logboek_ondertekenen(actor="Tom", pad=self.pad, dag="2026-05-01",
                                      tekenmap=self.map)
        self.assertEqual(uit["status"], "niet_ondertekend")


class TijdlijnBewaringTest(Basistest):
    def test_tijdlijn_geeft_items_en_svg(self):
        logboek = at.Logboek(self.pad)
        logboek.schrijf("Sanne", "start", nu=datetime(2026, 5, 1, 9, 0, tzinfo=timezone.utc))
        logboek.schrijf("Sanne", "klaar", nu=datetime(2026, 5, 1, 11, 0, tzinfo=timezone.utc))
        uit = at.tijdlijn_van_dag("2026-05-01", pad=self.pad)
        self.assertEqual(uit["status"], "getekend")
        self.assertEqual(len(uit["items"]), 2)
        self.assertIn("<svg", uit["svg"])
        self.assertEqual(uit["items"][-1]["offset_seconden"], 7200)

    def test_tijdlijn_zonder_regels(self):
        uit = at.tijdlijn_van_dag("2026-05-01", pad=self.pad)
        self.assertEqual(uit["status"], "leeg")

    def test_bewartermijn_instellen_en_verlopen_aanwijzen(self):
        logboek = at.Logboek(self.pad)
        logboek.schrijf("Sanne", "ingest", detail="productie: Najaarsdocu",
                        nu=datetime(2020, 1, 1, 9, 0, tzinfo=timezone.utc))
        config_pad = self.map / "logboekbewaring.json"
        uit = at.logboekbewaring_instellen("Najaarsdocu", 365, pad=self.pad)
        self.assertEqual(uit["status"], "ingesteld")
        # De configuratie staat naast het logboek.
        self.assertTrue((self.map / "logboekbewaring.json").is_file() or uit["config"]["Najaarsdocu"] == 365)
        verlopen = at.verlopen_logboekregels(pad=self.pad, nu=datetime(2026, 5, 1, tzinfo=timezone.utc))
        self.assertEqual(verlopen["status"], "verlopen")
        self.assertEqual(verlopen["verlopen"], 1)

    def test_geen_termijn_bewaart_alles(self):
        logboek = at.Logboek(self.pad)
        logboek.schrijf("Sanne", "ingest", detail="productie: Zonder",
                        nu=datetime(2020, 1, 1, 9, 0, tzinfo=timezone.utc))
        uit = at.verlopen_logboekregels(pad=self.pad, nu=datetime(2026, 5, 1, tzinfo=timezone.utc))
        self.assertEqual(uit["status"], "actueel")


class ProbleemControlesomTest(Basistest):
    def test_goed_geval_beschrijfbaar(self):
        uit = at.melding_bij_logprobleem(self.pad)
        self.assertEqual(uit["status"], "ok")
        self.assertEqual(at.lees_regels(self.pad), [])

    def test_logprobleem_als_pad_een_map_is(self):
        map_als_pad = self.map / "logboek-map"
        map_als_pad.mkdir()
        uit = at.melding_bij_logprobleem(map_als_pad)
        self.assertEqual(uit["status"], "waarschuwing")
        self.assertTrue(uit["probleem"])

    def test_controlesom_eerste_keer_en_herkennen(self):
        self.vul_logboek(2)
        c_pad = self.map / "logboek.controlesom"
        eerste = at.controlesom_van_logboek(pad=self.pad, controlesom_pad=c_pad)
        self.assertEqual(eerste["status"], "vastgelegd")
        tweede = at.controlesom_van_logboek(pad=self.pad, controlesom_pad=c_pad)
        self.assertEqual(tweede["status"], "herkend")

    def test_controlesom_merkt_wijziging(self):
        self.vul_logboek(2)
        c_pad = self.map / "logboek.controlesom"
        at.controlesom_van_logboek(pad=self.pad, controlesom_pad=c_pad)
        # Er wordt een regel bijgeschreven; de controlesom klopt niet meer met het bestand van de vorige.
        at.Logboek(self.pad).schrijf("Indringer", "knoeien")
        c_pad.write_text("doodbeest\n", encoding="utf-8")
        uit = at.controlesom_van_logboek(pad=self.pad, controlesom_pad=c_pad)
        self.assertEqual(uit["status"], "gewijzigd")

    def test_controlesom_meldt_kapotte_ketting(self):
        self.vul_logboek(2)
        regels = self.pad.read_text(encoding="utf-8").splitlines()
        gegeven = json.loads(regels[0])
        gegeven["actor"] = "Veranderd"
        regels[0] = json.dumps(gegeven, ensure_ascii=False, sort_keys=True)
        self.pad.write_text("\n".join(regels) + "\n", encoding="utf-8")
        uit = at.controlesom_van_logboek(pad=self.pad, controlesom_pad=self.map / "c.txt")
        self.assertEqual(uit["status"], "kapot")


if __name__ == "__main__":
    unittest.main()
