"""Tests voor groep DB (3000-boek 2061-2080): kaartveiligheid en schrijfbeveiliging.

Deze tests werken op echte tijdelijke bestanden (``tempfile``), niet op namaak. De
belangrijkste test is die waarin de bronkaart vóór en ná een handeling wordt
gehasht: de controlesommen moeten gelijk blijven, want de hele module belooft dat
de bronkaart nooit gewijzigd of gewist wordt.
"""
from __future__ import annotations

import tempfile
import unittest
from pathlib import Path

from inname import kaartveiligheid as kv


class SchrijfbeveiligingTest(unittest.TestCase):
    """2061, 2062, 2063 — de beveiliging aanzetten, de schakelaar en het blokkeren."""

    def test_beveiliging_pas_actief_als_alles_goed_staat(self) -> None:
        uit = kv.activeer_schrijfbeveiliging("CAM-A-001", gekoppeld=True,
                                             schakelaar_aan=True, alleen_lezen_bevestigd=True)
        self.assertEqual(uit["status"], "actief")
        self.assertTrue(uit["bewijs"])

    def test_beveiliging_niet_actief_noemt_wat_ontbreekt(self) -> None:
        uit = kv.activeer_schrijfbeveiliging("CAM-A-001", gekoppeld=True,
                                             schakelaar_aan=False, alleen_lezen_bevestigd=True)
        self.assertEqual(uit["status"], "niet_actief")
        self.assertIn("schakelaar staat uit", uit["ontbreekt"])

    def test_schakelaar_goed_en_waarschuwing(self) -> None:
        goed = kv.bewaak_beveiligingsschakelaar(kaarttype="SD", schakelaar_stand="aan")
        self.assertEqual(goed["status"], "goed")
        fout = kv.bewaak_beveiligingsschakelaar(kaarttype="SD", schakelaar_stand="uit")
        self.assertEqual(fout["status"], "waarschuwing")

    def test_kaarttype_zonder_schakelaar_is_niet_van_toepassing(self) -> None:
        uit = kv.bewaak_beveiligingsschakelaar(kaarttype="CFexpress", schakelaar_stand="aan")
        self.assertEqual(uit["status"], "niet_van_toepassing")

    def test_blokkeer_schrijven_binnen_en_buiten_de_bron(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            bron = Path(tmp) / "kaart"
            (bron / "dcim").mkdir(parents=True)
            binnen = bron / "dcim" / "kopie.mp4"
            buiten = Path(tmp) / "ssd" / "kopie.mp4"
            self.assertEqual(kv.blokkeer_schrijven_naar_bron(binnen, bron=bron)["status"],
                             "geblokkeerd")
            self.assertEqual(kv.blokkeer_schrijven_naar_bron(buiten, bron=bron)["status"],
                             "toegestaan")


class VergrendelingTest(unittest.TestCase):
    """2064, 2066, 2068, 2075 — vergrendelen, uitwerpen, opheffen en vrijgeven."""

    def test_vergrendeld_tot_vrijgave(self) -> None:
        self.assertEqual(kv.vergrendel_kaart("C-1")["status"], "vergrendeld")
        self.assertEqual(kv.vergrendel_kaart("C-1", vrijgegeven=True)["status"], "vrij")

    def test_uitwerpen_wacht_op_schrijfacties_en_eist_vergrendeling(self) -> None:
        self.assertEqual(kv.veilig_uitwerpen("C-1", vergrendeld=True,
                                             actieve_schrijfacties=2)["status"], "wacht")
        self.assertEqual(kv.veilig_uitwerpen("C-1", vergrendeld=False,
                                             actieve_schrijfacties=0)["status"], "geweigerd")
        self.assertEqual(kv.veilig_uitwerpen("C-1", vergrendeld=True,
                                             actieve_schrijfacties=0)["status"], "uitwerpbaar")

    def test_opheffen_eist_reden_en_bevoegde_rol(self) -> None:
        geen_reden = kv.ophef_vergrendeling("C-1", reden="  ", rol="beheerder")
        self.assertEqual(geen_reden["status"], "geweigerd")
        verkeerde_rol = kv.ophef_vergrendeling("C-1", reden="weer nodig", rol="operator")
        self.assertEqual(verkeerde_rol["status"], "geweigerd")
        goed = kv.ophef_vergrendeling("C-1", reden="weer nodig", rol="beheerder")
        self.assertEqual(goed["status"], "opgeheven")

    def test_opheffen_legt_de_reden_in_het_logboek_vast(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            log = Path(tmp) / "logboek.jsonl"
            kv.ophef_vergrendeling("C-1", reden="kaart hergebruiken", rol="beheerder",
                                   log_pad=log)
            regels = kv._lees_regels(log)
            self.assertEqual(regels[0]["reden"], "kaart hergebruiken")
            self.assertEqual(regels[0]["gebeurtenis"], "vergrendeling_opgeheven")

    def test_terug_naar_vrijgave_pas_na_goedkeuring(self) -> None:
        self.assertEqual(kv.kaart_terug_naar_vrijgave("C-1", inname_goedgekeurd=False)["status"],
                         "vergrendeld")
        self.assertEqual(kv.kaart_terug_naar_vrijgave("C-1", inname_goedgekeurd=True)["status"],
                         "vrijgegeven")


class FormatterenTest(unittest.TestCase):
    """2069, 2070, 2071, 2072, 2073 — formatteren en wissen voorkomen."""

    def test_bronkaart_markeren_is_gegevens_geen_schrijfactie(self) -> None:
        uit = kv.markeer_beschermde_bronkaart("C-1", bestemming="set-01")
        self.assertEqual(uit["status"], "beschermd")
        self.assertEqual(uit["rol"], "bronkaart")

    def test_formattering_geweigerd_bij_ingenomen_materiaal(self) -> None:
        self.assertEqual(kv.voorkom_formattering("C-1", reeds_ingenomen=True)["status"],
                         "geweigerd")
        self.assertEqual(kv.voorkom_formattering("C-1", reeds_ingenomen=False)["status"],
                         "toegestaan")

    def test_formatteren_pas_na_inname_en_controle(self) -> None:
        uit = kv.formatteren_na_bevestiging(inname_afgerond=True, controle_afgerond=False)
        self.assertEqual(uit["status"], "geweigerd")
        self.assertIn("controle nog niet afgerond", uit["bewijs"])
        self.assertEqual(kv.formatteren_na_bevestiging(inname_afgerond=True,
                                                       controle_afgerond=True)["status"],
                         "toegestaan")

    def test_alleen_beheerder_mag_formatteren(self) -> None:
        self.assertEqual(kv.formatteerbeveiliging_per_rol("beheerder")["status"], "toegestaan")
        self.assertEqual(kv.formatteerbeveiliging_per_rol("operator")["status"], "geweigerd")
        self.assertEqual(kv.formatteerbeveiliging_per_rol("stagiair")["status"], "geweigerd")

    def test_waarschuwing_bij_wissen_telt_niet_veiliggesteld(self) -> None:
        uit = kv.waarschuwing_bij_wissen(aantal_bestanden=10, veiliggesteld=4)
        self.assertEqual(uit["status"], "bevestiging_vereist")
        self.assertEqual(uit["nog_niet_veiliggesteld"], 6)
        veilig = kv.waarschuwing_bij_wissen(aantal_bestanden=5, veiliggesteld=5)
        self.assertEqual(veilig["status"], "veilig")


class NoterenTest(unittest.TestCase):
    """2074 en 2065 — vastleggen in het logboek, buiten de bronkaart."""

    def test_schrijfbeveiliging_wordt_vastgelegd_en_teruggelezen(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            log = Path(tmp) / "logboek.jsonl"
            kv.noteer_schrijfbeveiliging("C-1", "aan", log_pad=log)
            kv.noteer_schrijfbeveiliging("C-1", "uit", log_pad=log)
            geschiedenis = kv.schrijfbeveiligingsgeschiedenis("C-1", log_pad=log)
            self.assertEqual(geschiedenis["aantal"], 2)
            self.assertEqual(geschiedenis["laatste"], "uit")

    def test_onbekende_stand_wordt_geweigerd(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            with self.assertRaises(kv.KaartveiligheidError):
                kv.noteer_schrijfbeveiliging("C-1", "half", log_pad=Path(tmp) / "l.jsonl")

    def test_schrijfpoging_wordt_gelogd_en_geweigerd(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            log = Path(tmp) / "logboek.jsonl"
            uit = kv.waarschuw_bij_schrijfpoging(
                {"kaart_id": "C-1", "doel": "/kaart/dcim/x.mp4", "gebruiker": "anna"},
                log_pad=log)
            self.assertEqual(uit["status"], "geweigerd")
            regels = kv._lees_regels(log)
            self.assertEqual(regels[0]["gebeurtenis"], "schrijfpoging_geweigerd")
            self.assertEqual(regels[0]["gebruiker"], "anna")


class BeveiligingBijGebeurtenissenTest(unittest.TestCase):
    """2067, 2077, 2078, 2079, 2080 — per type, bij wisselen, vol, wissen en export."""

    def test_schrijfbeveiliging_per_type(self) -> None:
        self.assertEqual(kv.schrijfbeveiliging_per_type("SD")["status"], "aan")
        uit = kv.schrijfbeveiliging_per_type("SD", instelling={"SD": False})
        self.assertEqual(uit["status"], "uit")
        self.assertEqual(uit["bron"], "instelling")
        self.assertEqual(kv.schrijfbeveiliging_per_type("Onzin")["status"], "onbekend")

    def test_beveiliging_blijft_actief_bij_wisselen(self) -> None:
        actief = kv.beveiliging_bij_wisselen(huidige_vergrendeld=True, nieuwe_klaar=False)
        self.assertEqual(actief["status"], "actief")
        overdragen = kv.beveiliging_bij_wisselen(huidige_vergrendeld=True, nieuwe_klaar=True)
        self.assertEqual(overdragen["status"], "overdragen")

    def test_volle_kaart_wordt_vergrendeld(self) -> None:
        vol = kv.vergrendel_bij_volle_kaart("C-1", vrij_bytes=1024)
        self.assertEqual(vol["status"], "vergrendeld")
        ruim = kv.vergrendel_bij_volle_kaart("C-1", vrij_bytes=10 * 1024 ** 3)
        self.assertEqual(ruim["status"], "vrij")

    def test_onbedoeld_wissen_ongedaan_binnen_en_buiten_venster(self) -> None:
        binnen = kv.onbedoeld_wissen_ongedaan(
            {"doel": "/werk/ssd/x.mp4", "bron": "/kaart"}, verstreken_seconden=5)
        self.assertEqual(binnen["status"], "ongedaan_gemaakt")
        te_laat = kv.onbedoeld_wissen_ongedaan(
            {"doel": "/werk/ssd/x.mp4", "bron": "/kaart"}, verstreken_seconden=120)
        self.assertEqual(te_laat["status"], "te_laat")

    def test_export_blijft_beveiligd(self) -> None:
        self.assertEqual(kv.schrijfbeveiliging_bij_export("C-1", vergrendeld=True,
                                                          export_actief=True)["status"],
                         "beveiligd")
        self.assertEqual(kv.schrijfbeveiliging_bij_export("C-1", vergrendeld=False,
                                                          export_actief=True)["status"],
                         "onveilig")


class BronIntactTest(unittest.TestCase):
    """2076 en 2063 — het echte bewijs: de bronkaart blijft ongewijzigd."""

    def _maak_bron(self, tmp: str) -> Path:
        bron = Path(tmp) / "kaart"
        (bron / "dcim" / "100media").mkdir(parents=True)
        (bron / "dcim" / "100media" / "clip0001.mp4").write_bytes(b"ftyp" + b"\x00" * 40)
        (bron / "dcim" / "100media" / "clip0002.mp4").write_bytes(b"ftyp" + b"\x01" * 88)
        (bron / "dcim" / "catalog.xml").write_text("<xml>kaart</xml>", encoding="utf-8")
        return bron

    def test_bron_blijft_ongewijzigd_voor_en_na_inname(self) -> None:
        """De kernbelofte: hashes vóór en ná zijn gelijk, en schrijven wordt geweigerd."""
        with tempfile.TemporaryDirectory() as tmp:
            bron = self._maak_bron(tmp)
            voor = kv.hashes_van_bron(bron)

            # Een nagebootste inname: de kaart wordt alleen-lezen gelezen via open_bron.
            for naam in sorted(voor):
                with kv.open_bron(bron / naam) as bestand:
                    bestand.read()

            # Elke schrijfpoging op de bronkaart wordt aan de poort geweigerd.
            with self.assertRaises(kv.KaartveiligheidError):
                kv.open_bron(bron / "dcim" / "100media" / "clip0001.mp4", modus="wb")
            with self.assertRaises(kv.KaartveiligheidError):
                kv.open_bron(bron / "catalog.xml", modus="a")

            na = kv.hashes_van_bron(bron)
            self.assertEqual(voor, na, "de bronkaart is toch veranderd tijdens de inname")

            verklaring = kv.verklaar_bron_intact(voor, na, kaart_id="C-1")
            self.assertEqual(verklaring["status"], "intact")
            self.assertEqual(verklaring["aantal_bestanden"], 3)

    def test_verklaring_meldt_een_wijziging_als_die_er_is(self) -> None:
        voor = {"a.mp4": "11", "b.mp4": "22"}
        na = {"a.mp4": "99", "b.mp4": "22", "c.mp4": "33"}
        uit = kv.verklaar_bron_intact(voor, na)
        self.assertEqual(uit["status"], "gewijzigd")
        self.assertEqual(uit["gewijzigd"], ["a.mp4"])
        self.assertEqual(uit["toegevoegd"], ["c.mp4"])

    def test_blokkeren_houdt_een_schrijfactie_van_de_bron(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            bron = self._maak_bron(tmp)
            voor = kv.hashes_van_bron(bron)
            doel_op_bron = bron / "dcim" / "100media" / "clip0003.mp4"
            besluit = kv.blokkeer_schrijven_naar_bron(doel_op_bron, bron=bron)
            self.assertEqual(besluit["status"], "geblokkeerd")
            # De blokkade is echt: er is niets geschreven.
            self.assertFalse(doel_op_bron.exists())
            self.assertEqual(voor, kv.hashes_van_bron(bron))


class OptietabelTest(unittest.TestCase):
    """De optietabel hoort de twintig opties van groep DB te bevatten."""

    def test_twintig_opties_met_nummers_2061_tot_2080(self) -> None:
        nummers = [nummer for nummer, _, _ in kv.OPTIES]
        self.assertEqual(nummers, list(range(2061, 2081)))

    def test_elke_optie_wijst_naar_een_bestaande_functie(self) -> None:
        for _, _, functie in kv.OPTIES:
            self.assertTrue(callable(getattr(kv, functie, None)),
                            f"functie {functie} ontbreekt in de module")

    def test_nog_na_te_gaan_heeft_altijd_een_reden(self) -> None:
        self.assertTrue(kv.NOG_NA_TE_GAAN)
        for punt in kv.NOG_NA_TE_GAAN:
            self.assertTrue(punt["onderwerp"])
            self.assertTrue(punt["waarom"])


if __name__ == "__main__":
    unittest.main()
