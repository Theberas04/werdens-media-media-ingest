"""Tests voor groep E (250-boek 70-86): cloudplatformen en synchronisatie.

Er wordt niets naar buiten gestuurd: alles wordt getoetst op bestanden in een
tijdelijke map en op gewone takenlijsten.
"""
from __future__ import annotations

import tempfile
import unittest
from datetime import datetime
from pathlib import Path

from doorgifte.cloud import S3Bestemming

from doorgifte import cloud_synchronisatie as cs
class PlatformenTest(unittest.TestCase):
    def test_optie70_extra_synchronisatiediensten_laten_microsoft_erbuiten(self) -> None:
        uit = cs.extra_synchronisatiediensten()
        namen = [d["naam"] for d in uit]
        self.assertIn("Dropbox", namen)
        self.assertIn("Box", namen)
        self.assertNotIn("Microsoft OneDrive", namen)
        self.assertNotIn("SharePoint", namen)
        for dienst in uit:
            self.assertTrue(dienst["mapnaam"])
            self.assertTrue(dienst["eerste_punt"])

    def test_optie71_voorinstellingen_van_wasabi_backblaze_en_minio(self) -> None:
        alles = cs.s3_voorinstellingen()
        self.assertIn("Wasabi", alles)
        self.assertIn("Backblaze B2", alles)
        self.assertIn("MinIO", alles)
        wasabi = cs.s3_voorinstellingen(naam="Wasabi")
        self.assertEqual(wasabi["regio"], "eu-central-1")
        self.assertTrue(wasabi["eindpunt"].startswith("https://"))

    def test_optie71_onbekende_aanbieder_wordt_gemeld(self) -> None:
        with self.assertRaises(cs.SyncError):
            cs.s3_voorinstellingen(naam="Dropbox")

    def test_optie71_bouwt_een_echte_s3_bestemming(self) -> None:
        bestemming = cs.maak_s3_bestemming("Wasabi", "materiaal", "ID", "geheim")
        self.assertIsInstance(bestemming, S3Bestemming)
        self.assertEqual(bestemming.emmer, "materiaal")
        self.assertIn("wasabisys.com", bestemming.eindpunt)


class StructuurTest(unittest.TestCase):
    def test_optie72_spiegelt_de_mapstructuur(self) -> None:
        uit = cs.spiegel_structuur(
            ["Bruiloft/2026-12-15/CAM-A-001/clip01.mov",
             "Bruiloft/2026-12-15/CAM-A-001/clip02.mov",
             "Bruiloft/2026-12-15/CAM-B-002/clip03.mov"],
            "/cloud/Werdens Media Ingest")
        self.assertEqual(len(uit["mappen"]), 2)
        self.assertIn("CAM-A-001", uit["mappen"][0])
        self.assertTrue(all(m.startswith("/cloud/Werdens Media Ingest") for m in uit["mappen"]))

    def test_optie72_rare_tekens_maken_geen_extra_mapniveau(self) -> None:
        uit = cs.spiegel_structuur(["Bruiloft: deel 2/3?/clip.mov"], "/cloud")
        self.assertTrue(all(":" not in m for m in uit["mappen"]))
        self.assertNotIn("/3?", " ".join(uit["mappen"]))


class VolgordeTest(unittest.TestCase):
    def test_optie73_klein_eerst_is_standaard(self) -> None:
        bestanden = [{"naam": "groot.mov", "bytes": 9000}, {"naam": "klein.mov", "bytes": 100}]
        uit = cs.slimme_uploadvolgorde(bestanden)
        self.assertEqual([b["naam"] for b in uit], ["klein.mov", "groot.mov"])

    def test_optie73_groot_eerst_en_belangrijk_eerst(self) -> None:
        bestanden = [{"naam": "a", "bytes": 10}, {"naam": "b", "bytes": 9000},
                     {"naam": "c", "bytes": 5000, "belangrijk": True}]
        groot = cs.slimme_uploadvolgorde(bestanden, modus="groot_eerst")
        self.assertEqual([b["naam"] for b in groot], ["b", "c", "a"])
        belangrijk = cs.slimme_uploadvolgorde(bestanden, modus="belangrijk_eerst")
        self.assertEqual(belangrijk[0]["naam"], "c")

    def test_optie73_onbekende_modus_valt_terug_op_klein_eerst(self) -> None:
        bestanden = [{"naam": "groot", "bytes": 9000}, {"naam": "klein", "bytes": 1}]
        self.assertEqual(cs.slimme_uploadvolgorde(bestanden, modus="onzin")[0]["naam"], "klein")


class GoedkeuringTest(unittest.TestCase):
    def test_optie74_alleen_goedgekeurde_producties_gaan_door(self) -> None:
        taken = [{"shoot": "Bruiloft", "card_id": "A-001"},
                 {"shoot": "Sportdag", "card_id": "B-002"}]
        uit = cs.upload_na_goedkeuring(taken, {"Bruiloft": "Sanne"})
        self.assertEqual([t["card_id"] for t in uit["vrijgegeven"]], ["A-001"])
        self.assertEqual(uit["vrijgegeven"][0]["goedgekeurd_door"], "Sanne")
        self.assertEqual([t["card_id"] for t in uit["tegengehouden"]], ["B-002"])

    def test_optie74_lege_goedkeuring_houdt_alles_tegen(self) -> None:
        uit = cs.upload_na_goedkeuring([{"shoot": "Bruiloft"}], {})
        self.assertEqual(uit["vrijgegeven"], [])
        self.assertEqual(len(uit["tegengehouden"]), 1)


class GeschiedenisTest(unittest.TestCase):
    def test_optie75_geeft_een_tijdlijn_per_bestand(self) -> None:
        uit = cs.uploadgeschiedenis([
            {"bestand": "clip01.mov", "dienst": "Dropbox", "tijd": "2026-12-15T10:00:00"},
            {"bestand": "clip01.mov", "dienst": "OneDrive", "tijd": "2026-12-14T09:00:00"},
        ])
        self.assertEqual(uit["bestanden"], 1)
        self.assertEqual(uit["per_bestand"]["clip01.mov"][0]["dienst"], "OneDrive")
        self.assertEqual(uit["upload_momenten"], 2)

    def test_optie75_slaat_regels_zonder_bestand_over(self) -> None:
        uit = cs.uploadgeschiedenis([{"dienst": "Dropbox"}])
        self.assertEqual(uit["bestanden"], 0)

    def test_optie76_ziet_wat_al_in_de_cloud_staat(self) -> None:
        lokaal = [{"naam": "clip01.mov", "sha256": "AA", "bytes": 100},
                  {"naam": "clip02.mov", "sha256": "BB", "bytes": 200}]
        in_cloud = [{"naam": "clip01.mov", "sha256": "aa", "bytes": 100}]
        uit = cs.dubbele_upload(lokaal, in_cloud)
        self.assertEqual([b["naam"] for b in uit["nieuw"]], ["clip02.mov"])
        self.assertEqual([b["naam"] for b in uit["aanwezig"]], ["clip01.mov"])

    def test_optie76_valt_terug_op_naam_en_grootte_zonder_hash(self) -> None:
        lokaal = [{"naam": "clip01.mov", "bytes": 100}]
        uit = cs.dubbele_upload(lokaal, [{"naam": "clip01.mov", "bytes": 100}])
        self.assertEqual(len(uit["aanwezig"]), 1)


class OpslagTest(unittest.TestCase):
    def test_optie77_waarschuwt_bijna_vol(self) -> None:
        uit = cs.opslaglimiet(950, 1000)
        self.assertTrue(uit["bijna_vol"])
        self.assertEqual(uit["vrij"], 50)
        ruim = cs.opslaglimiet(100, 1000)
        self.assertFalse(ruim["bijna_vol"])

    def test_optie77_zonder_limiet_valt_niets_te_bewaken(self) -> None:
        uit = cs.opslaglimiet(100, 0)
        self.assertFalse(uit["bijna_vol"])
        self.assertIsNone(uit["deel"])


class VersleutelingTest(unittest.TestCase):
    def test_optie78_versleutelen_en_terugdraaien(self) -> None:
        inhoud = b"geheim beeldmateriaal" * 100
        cipher = cs.versleutel(inhoud, "sleutel-van-de-klant")
        self.assertNotEqual(cipher, inhoud)
        self.assertEqual(cs.ontsleutel(cipher, "sleutel-van-de-klant"), inhoud)

    def test_optie78_verkeerde_sleutel_geeft_niets_terug(self) -> None:
        cipher = cs.versleutel(b"beeld" * 50, "goed")
        self.assertNotEqual(cs.ontsleutel(cipher, "fout"), b"beeld" * 50)

    def test_optie78_lege_sleutel_wordt_geweigerd(self) -> None:
        with self.assertRaises(cs.SyncError):
            cs.versleutel(b"x", "")

    def test_optie78_afdruk_verraadt_de_sleutel_niet_maar_is_vast(self) -> None:
        afdruk = cs.sleutelafdruk("sleutel-van-de-klant")
        self.assertEqual(len(afdruk), 64)
        self.assertNotIn("sleutel", afdruk)
        self.assertEqual(afdruk, cs.sleutelafdruk("sleutel-van-de-klant"))

    def test_optie78_versleutelt_een_hele_map_en_RUIMT_niets_op(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            bron = Path(tmp) / "bron"
            bron.mkdir()
            (bron / "clip01.mov").write_bytes(b"beeldmateriaal" * 20)
            (bron / "sub").mkdir()
            (bron / "sub" / "clip02.mov").write_bytes(b"geluid" * 10)
            doel = Path(tmp) / "versleuteld"
            uit = cs.versleuteld_verzenden(bron, doel, "sleutel")
            self.assertEqual(uit["aantal"], 2)
            self.assertTrue((doel / "clip01.mov.enc").is_file())
            self.assertTrue((doel / "sub" / "clip02.mov.enc").is_file())
            # De bron staat er nog onveranderd.
            self.assertEqual((bron / "clip01.mov").read_bytes(), b"beeldmateriaal" * 20)
            self.assertEqual(len(uit["sleutelafdruk"]), 64)

    def test_optie78_weigert_een_bron_die_niet_bestaat(self) -> None:
        with self.assertRaises(cs.SyncError):
            cs.versleuteld_verzenden("/bestaat/echt/niet", "/tmp/doel", "sleutel")


class OpruimTest(unittest.TestCase):
    def test_optie79_wijst_oude_uploads_aan(self) -> None:
        uit = cs.cloudopruiming([
            {"productie": "Bruiloft", "datum": "2026-01-01"},
            {"productie": "Sportdag", "datum": "2026-12-10"},
        ], ouder_dan_dagen=90, nu=datetime(2026, 12, 16))
        self.assertEqual([r["productie"] for r in uit["verwijderen"]], ["Bruiloft"])

    def test_optie79_beleid_koel_verplaatst_in_plaats_van_verwijderen(self) -> None:
        uit = cs.cloudopruiming([{"productie": "Oud", "datum": "2026-01-01"}],
                                beleid="koel", nu=datetime(2026, 12, 16))
        self.assertEqual(uit["verwijderen"], [])
        self.assertEqual(len(uit["koel"]), 1)

    def test_optie80_maakt_een_deelbare_link(self) -> None:
        uit = cs.deelbare_link("Bruiloft Van Dijk", token="abc123")
        self.assertEqual(uit["stuk"], "bruiloft-van-dijk")
        self.assertTrue(uit["link"].endswith("bruiloft-van-dijk-abc123"))
        self.assertIn("abc123", uit["link"])

    def test_optie80_zonder_token_maakt_er_toch_een(self) -> None:
        uit = cs.deelbare_link("Bruiloft")
        self.assertEqual(len(uit["token"]), 16)
        self.assertTrue(uit["link"].startswith("https://"))


class RapportTest(unittest.TestCase):
    def test_optie81_markeert_een_volledige_productie(self) -> None:
        uit = cs.uploadrapport_dag(
            voltooide=[{"shoot": "Bruiloft", "bytes": 100, "completed_utc": "2026-12-15T10:00:00"},
                       {"shoot": "Sportdag", "bytes": 50, "completed_utc": "2026-12-15T11:00:00"}],
            wachtende=[{"shoot": "Sportdag"}],
            datum="2026-12-15")
        self.assertEqual(uit["volledig"], ["Bruiloft"])
        self.assertEqual(uit["per_productie"]["Bruiloft"]["bytes"], 100)
        self.assertFalse(uit["per_productie"]["Sportdag"]["volledig"])

    def test_optie81_zonder_datum_telt_alles(self) -> None:
        uit = cs.uploadrapport_dag(
            voltooide=[{"shoot": "Bruiloft", "bytes": 10, "completed_utc": "2020-01-01T00:00:00"}],
            wachtende=[])
        self.assertEqual(uit["volledig"], ["Bruiloft"])

    def test_optie82_hervat_bij_de_oudste_open_taak(self) -> None:
        uit = cs.hervat_na_storing([
            {"card_id": "B-002", "status": "wachtend", "added_utc": "2026-12-15T10:00:00"},
            {"card_id": "A-001", "status": "wachtend", "added_utc": "2026-12-13T10:00:00"},
            {"card_id": "C-003", "status": "voltooid", "added_utc": "2026-12-12T10:00:00"},
        ])
        self.assertEqual(uit["startpunt"], "A-001")
        self.assertEqual(uit["aantal"], 2)

    def test_optie82_zonder_open_taken(self) -> None:
        uit = cs.hervat_na_storing([{"card_id": "A", "status": "voltooid"}])
        self.assertIsNone(uit["startpunt"])
        self.assertIn("niets meer", uit["tekst"])

    def test_optie83_venster_over_middernacht(self) -> None:
        self.assertTrue(cs.nachtvenster(datetime(2026, 12, 16, 23, 0))["binnen_venster"])
        self.assertTrue(cs.nachtvenster(datetime(2026, 12, 16, 3, 0))["binnen_venster"])
        self.assertFalse(cs.nachtvenster(datetime(2026, 12, 16, 12, 0))["binnen_venster"])

    def test_optie83_gewoon_venster_binnen_een_dag(self) -> None:
        uit = cs.nachtvenster(datetime(2026, 12, 16, 10, 0), start_uur=9, eind_uur=17)
        self.assertTrue(uit["binnen_venster"])


class AccountsControleTest(unittest.TestCase):
    def test_optie84_groepeert_accounts_per_klant(self) -> None:
        uit = cs.accounts_per_klant([
            {"naam": "cloud-bruiloft", "klant": "Familie Van Dijk", "dienst": "Dropbox"},
            {"naam": "cloud-sport", "klant": "Sportclub", "dienst": "Box"},
        ])
        self.assertIn("Familie Van Dijk", uit["per_klant"])
        self.assertEqual(uit["dubbel"], [])

    def test_optie84_meldt_dubbele_accountnamen(self) -> None:
        uit = cs.accounts_per_klant([
            {"naam": "cloud", "klant": "A"}, {"naam": "cloud", "klant": "B"}])
        self.assertEqual(uit["dubbel"], ["cloud"])

    def test_optie85_ziet_onveranderde_afwijkende_en_ontbrekende_bestanden(self) -> None:
        uit = cs.cloudcontrole(
            cloud_bestanden=[{"naam": "a.mov", "sha256": "AA"},
                             {"naam": "b.mov", "sha256": "XX"}],
            verwacht={"a.mov": "aa", "b.mov": "BB", "c.mov": "CC"})
        self.assertEqual(uit["onveranderd"], ["a.mov"])
        self.assertEqual(uit["afwijkend"], ["b.mov"])
        self.assertEqual(uit["ontbrekend"], ["c.mov"])

    def test_optie86_spoedupload_zet_een_productie_vooraan(self) -> None:
        taken = [{"shoot": "Sportdag", "card_id": "B-001"},
                 {"shoot": "Bruiloft", "card_id": "A-001"},
                 {"shoot": "Sportdag", "card_id": "B-002"}]
        uit = cs.spoedupload(taken, productie="Sportdag")
        self.assertEqual([t["card_id"] for t in uit], ["B-001", "B-002", "A-001"])


class LijstTest(unittest.TestCase):
    def test_opties_dekt_70_tot_en_met_86(self) -> None:
        nummers = [nummer for nummer, _, _ in cs.OPTIES]
        self.assertEqual(nummers, list(range(70, 87)))
        for nummer, titel, functie in cs.OPTIES:
            with self.subTest(nummer=nummer):
                self.assertTrue(titel)
                self.assertTrue(callable(getattr(cs, functie)))

    def test_beschrijf_toont_de_groep(self) -> None:
        tekst = cs.beschrijf()
        self.assertIn("Cloudplatformen en synchronisatie", tekst)
        self.assertIn("extra_synchronisatiediensten", tekst)
        self.assertIn("Spoedupload", tekst)


if __name__ == "__main__":
    unittest.main()
