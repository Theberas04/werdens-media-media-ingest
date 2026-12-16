"""Tests voor groep N (250-boek 220-235): koppelingen met andere software."""
from __future__ import annotations

import csv
import json
import tempfile
import unittest
import xml.etree.ElementTree as Et
from datetime import datetime
from email import message_from_bytes
from pathlib import Path

from werkspoor import koppelingen_software as koppelingen
def _maak_bron(map_: Path, *, kaart: str = "A001", opname: str = "2026-12-14") -> Path:
    """Een nagebootste gecontroleerde kopie met een manifest van twee clips."""
    bron = map_ / "bron"
    bron.mkdir(parents=True, exist_ok=True)
    manifest = {
        "card_id": kaart,
        "shoot": "testproductie",
        "created": opname,
        "files": [
            {"path": "DCIM/C001.MP4", "name": "C001.MP4", "size": 1000,
             "sha256": "a" * 64},
            {"path": "DCIM/C002.MP4", "name": "C002.MP4", "size": 2000,
             "sha256": "b" * 64},
        ],
    }
    (bron / "WERDENS_MEDIA_SHA256.json").write_text(
        json.dumps(manifest, ensure_ascii=False), encoding="utf-8")
    return bron


class TijdcodeTest(unittest.TestCase):
    def test_omrekening_heen_en_terug(self) -> None:
        for tijdcode in ("00:00:00:00", "01:00:00:12", "10:23:45:24"):
            frames = koppelingen.tijdcode_naar_frames(tijdcode, 25)
            self.assertEqual(koppelingen.frames_naar_tijdcode(frames, 25), tijdcode)

    def test_omrekening_klopt_met_de_hand(self) -> None:
        # 1 uur bij 25 bps is 90000 frames.
        self.assertEqual(koppelingen.tijdcode_naar_frames("01:00:00:00", 25), 90000)
        self.assertEqual(koppelingen.frames_naar_tijdcode(90012, 25), "01:00:00:12")

    def test_puntkomma_mag_voor_dropframe(self) -> None:
        self.assertEqual(koppelingen.tijdcode_naar_frames("00:00:01;00", 25), 25)

    def test_onzin_wordt_geweigerd(self) -> None:
        with self.assertRaises(ValueError):
            koppelingen.tijdcode_naar_frames("12:00", 25)
        with self.assertRaises(ValueError):
            koppelingen.tijdcode_naar_frames("00:00:00:99", 25)
        with self.assertRaises(ValueError):
            koppelingen.frames_naar_tijdcode(-1, 25)


class MontageTest(unittest.TestCase):
    def setUp(self) -> None:
        self.map = Path(tempfile.mkdtemp())
        self.bron = _maak_bron(self.map)

    def test_montagemap_zet_mappen_en_een_geldig_xml_bestand_neer(self) -> None:
        doel = self.map / "project"
        uit = koppelingen.montagemap_klaarzetten(self.bron, doel)
        self.assertEqual(uit["aantal_clips"], 2)
        for onderdeel in koppelingen.PROJECTMAPPEN:
            self.assertTrue((doel / onderdeel).is_dir())
        xml_pad = Path(uit["overdracht"])
        boom = Et.parse(xml_pad)
        clipitems = boom.findall(".//clipitem")
        self.assertEqual(len(clipitems), 2)
        self.assertEqual(boom.getroot().tag, "xmeml")

    def test_asset_import_schrijft_json_en_csv_met_de_vaste_kolommen(self) -> None:
        doel = self.map / "mam"
        uit = koppelingen.asset_import(self.bron, doel, systeem="Voorbeeld MAM")
        self.assertEqual(uit["aantal"], 2)
        pakket = json.loads(Path(uit["json"]).read_text(encoding="utf-8"))
        self.assertEqual(pakket["systeem"], "Voorbeeld MAM")
        with Path(uit["csv"]).open(encoding="utf-8") as stream:
            rijen = list(csv.DictReader(stream))
        self.assertEqual(list(rijen[0].keys()), list(koppelingen.MAM_KOLOMMEN))
        self.assertEqual(len(rijen), 2)

    def test_montagebins_maakt_mappen_en_een_binsbestand(self) -> None:
        doel = self.map / "bins"
        uit = koppelingen.montagebins(self.bron, doel, per="kaart")
        self.assertEqual(uit["aantal_bins"], 1)
        self.assertIn("A001", uit["bins"])
        self.assertTrue((doel / "A001").is_dir())
        inhoud = json.loads((doel / "bins.json").read_text(encoding="utf-8"))
        self.assertEqual(inhoud["bins"]["A001"]["aantal"], 2)

    def test_montagebins_per_dag_gebruikt_de_opnamedatum(self) -> None:
        doel = self.map / "bins-dag"
        uit = koppelingen.montagebins(self.bron, doel, per="dag", opname="2026-12-14")
        self.assertIn("2026-12-14", uit["bins"])

    def test_montagebins_weigert_een_onbekende_indeling(self) -> None:
        with self.assertRaises(ValueError):
            koppelingen.montagebins(self.bron, self.map / "x", per="verkeerd")

    def test_leeg_project_zet_mappen_en_een_projectbestand_neer(self) -> None:
        doel = self.map / "leeg"
        uit = koppelingen.leeg_project(doel, naam="demo", fps=50.0)
        for onderdeel in koppelingen.PROJECTMAPPEN:
            self.assertTrue((doel / onderdeel).is_dir())
        instellingen = json.loads(Path(uit["projectbestand"]).read_text(encoding="utf-8"))
        self.assertEqual(instellingen["naam"], "demo")
        self.assertEqual(instellingen["fps"], 50.0)


class FormaatTest(unittest.TestCase):
    def setUp(self) -> None:
        self.map = Path(tempfile.mkdtemp())

    def test_tijdcode_overzicht_rekent_om_en_schrijft_csv(self) -> None:
        uit = koppelingen.tijdcode_overzicht(
            [{"naam": "C001.MP4", "start_tijdcode": "01:00:00:00"}],
            self.map, fps=25)
        self.assertEqual(uit["fouten"], [])
        self.assertEqual(uit["regels"][0]["start_frames"], 90000)
        with Path(uit["doel"]).open(encoding="utf-8") as stream:
            rijen = list(csv.DictReader(stream))
        self.assertEqual(rijen[0]["naam"], "C001.MP4")

    def test_tijdcode_overzicht_meldt_een_kromme_tijdcode(self) -> None:
        uit = koppelingen.tijdcode_overzicht(
            [{"naam": "C001.MP4", "start_tijdcode": "onzin"}], self.map, fps=25)
        self.assertEqual(len(uit["fouten"]), 1)

    def test_kleurworkflow_schrijft_een_echte_cube_lut(self) -> None:
        doel = self.map / "kleur"
        uit = koppelingen.kleurworkflow(doel, naam="werdens", grootte=3)
        regels = Path(uit["lut"]).read_text(encoding="utf-8").splitlines()
        # vier kopregels plus 3^3 = 27 punten.
        self.assertEqual(len(regels), 4 + 27)
        self.assertIn("LUT_3D_SIZE 3", regels[1])
        self.assertTrue((doel / "kleurpijplijn.json").is_file())

    def test_ondertiteling_schrijft_een_srt_bestand(self) -> None:
        doel = self.map / "subs"
        uit = koppelingen.ondertiteling(
            [{"begin": 0.0, "eind": 2.5, "tekst": "Hallo"},
             {"begin": "00:00:03:00", "eind": "00:00:05:00", "tekst": "Wereld"}],
            doel, fps=25)
        self.assertEqual(uit["aantal"], 2)
        self.assertEqual(uit["problemen"], [])
        tekst = (doel / "ondertiteling.srt").read_text(encoding="utf-8")
        self.assertIn("00:00:00,000 --> 00:00:02,500", tekst)
        self.assertIn("00:00:05,000", tekst)

    def test_ondertiteling_meldt_een_overlap(self) -> None:
        uit = koppelingen.ondertiteling(
            [{"begin": 0, "eind": 5, "tekst": "een"},
             {"begin": 2, "eind": 4, "tekst": "twee"}], self.map / "s2")
        self.assertTrue(uit["problemen"])

    def test_srt_tijd_noteert_milliseconden(self) -> None:
        self.assertEqual(koppelingen.srt_tijd(3661.5), "01:01:01,500")


class PlanningTest(unittest.TestCase):
    def setUp(self) -> None:
        self.map = Path(tempfile.mkdtemp())

    def test_planning_leest_een_csv(self) -> None:
        pad = self.map / "planning.csv"
        pad.write_text("datum,productie,kaarten,locatie\n2026-12-15,serie A,3,studio\n"
                       "2026-12-14,docu,2,buiten\n", encoding="utf-8")
        uit = koppelingen.planning_inlezen(pad)
        self.assertEqual(uit["aantal"], 2)
        self.assertEqual(uit["eerste"], "2026-12-14")
        self.assertEqual(uit["dagen"][0]["productie"], "docu")

    def test_planning_leest_json_en_schrijft_het_weg(self) -> None:
        pad = self.map / "planning.json"
        pad.write_text(json.dumps([{"datum": "2026-12-16", "productie": "clip",
                                    "kaarten": 1}]), encoding="utf-8")
        doel = self.map / "genormaliseerd.json"
        uit = koppelingen.planning_inlezen(pad, schrijf_naar=doel)
        self.assertEqual(uit["aantal"], 1)
        self.assertTrue(doel.is_file())

    def test_planning_weigert_een_ontbrekend_bestand(self) -> None:
        with self.assertRaises(FileNotFoundError):
            koppelingen.planning_inlezen(self.map / "bestaat-niet.csv")


class DienstTest(unittest.TestCase):
    def setUp(self) -> None:
        self.map = Path(tempfile.mkdtemp())

    def test_weekrapport_schrijft_een_leesbaar_eml_bestand(self) -> None:
        pad = self.map / "week.eml"
        uit = koppelingen.weekrapport_email(
            {"week": "wk50", "kaarten": 42, "bytes": 5 * 1000 ** 4,
             "afgerond": 40, "mislukt": 2},
            pad, van="tom@werdens.nl", aan="productie@werdens.nl")
        bericht = message_from_bytes(pad.read_bytes())
        self.assertEqual(bericht["To"], "productie@werdens.nl")
        self.assertIn("wk50", bericht["Subject"])
        self.assertIn("42", bericht.get_payload(decode=True).decode())

    def test_dashboard_status_schrijft_json_en_html(self) -> None:
        doel = self.map / "dash"
        uit = koppelingen.dashboard_status(
            {"productie": "serie A", "kaart": "A001", "voortgang": 75, "status": "bezig"},
            doel)
        kaart = json.loads(Path(uit["json"]).read_text(encoding="utf-8"))
        self.assertEqual(kaart["status"], "bezig")
        self.assertIn("serie A", Path(uit["html"]).read_text(encoding="utf-8"))

    def test_dashboard_ontsnapt_tekst_in_de_html(self) -> None:
        doel = self.map / "dash2"
        uit = koppelingen.dashboard_status({"productie": "<script>"}, doel)
        html = Path(uit["html"]).read_text(encoding="utf-8")
        self.assertNotIn("<script>", html)

    def test_teamkanaal_melding_gebruikt_de_juiste_sleutel(self) -> None:
        slack = koppelingen.teamkanaal_melding("klaar", self.map / "s.json", kanaal="slack")
        self.assertIn("text", slack["payload"])
        discord = koppelingen.teamkanaal_melding("klaar", self.map / "d.json", kanaal="discord")
        self.assertIn("content", discord["payload"])
        teams = koppelingen.teamkanaal_melding("klaar", self.map / "t.json", kanaal="teams")
        self.assertEqual(teams["payload"]["@type"], "MessageCard")

    def test_teamkanaal_weigert_een_onbekend_kanaal(self) -> None:
        with self.assertRaises(ValueError):
            koppelingen.teamkanaal_melding("klaar", self.map / "x.json", kanaal="fax")

    def test_agenda_schrijft_ics_met_de_juiste_gebeurtenissen(self) -> None:
        pad = self.map / "agenda.ics"
        uit = koppelingen.agenda_ics(
            [{"titel": "Inname serie A", "begin": datetime(2026, 12, 15, 9, 0),
              "eind": datetime(2026, 12, 15, 11, 0), "locatie": "Studio 1"}], pad)
        self.assertEqual(uit["aantal"], 1)
        tekst = pad.read_text(encoding="utf-8")
        self.assertEqual(tekst.count("BEGIN:VEVENT"), 1)
        self.assertIn("DTSTART:20261215T090000Z", tekst)
        self.assertIn("LOCATION:Studio 1", tekst)
        self.assertTrue(tekst.startswith("BEGIN:VCALENDAR"))
        self.assertTrue(tekst.rstrip().endswith("END:VCALENDAR"))

    def test_ics_wordt_geescaped(self) -> None:
        self.assertEqual(koppelingen._ics_escape("a,b;c"), "a\\,b\\;c")


class GereedschapTest(unittest.TestCase):
    def setUp(self) -> None:
        self.map = Path(tempfile.mkdtemp())

    def test_backuptaak_levert_een_opdrachtregel_per_gereedschap(self) -> None:
        uit = koppelingen.backup_taak(
            {"gereedschap": "restic", "bron": "/kaart", "bestemming": "/nas/backup"},
            self.map)
        self.assertIn("restic", uit["opdracht"])
        self.assertIn("/nas/backup", uit["opdracht"])
        self.assertTrue((self.map / "backuptaak.json").is_file())

    def test_backuptaak_weigert_onbekend_gereedschap(self) -> None:
        with self.assertRaises(ValueError):
            koppelingen.backup_taak({"gereedschap": "onzin", "bron": "/a",
                                     "bestemming": "/b"}, self.map)

    def test_wachtwoordkluis_schrijft_een_csv_met_de_juiste_kolommen(self) -> None:
        pad = self.map / "kluis.csv"
        uit = koppelingen.wachtwoordkluis(
            [{"naam": "NAS", "gebruikersnaam": "tom", "wachtwoord": "geheim",
              "url": "https://nas.local"}], pad, map_naam="werk")
        with pad.open(encoding="utf-8") as stream:
            rijen = list(csv.DictReader(stream))
        self.assertEqual(list(rijen[0].keys()), list(koppelingen.KLUIS_KOLOMMEN))
        self.assertEqual(rijen[0]["login_username"], "tom")
        self.assertEqual(rijen[0]["name"], "NAS")

    def test_cameratools_normaliseert_een_camerarapport(self) -> None:
        pad = self.map / "camera.csv"
        pad.write_text("Name,Camera,Timecode,Duration\n"
                       "C001.MP4,A-cam,01:00:00:00,00:00:10:00\n", encoding="utf-8")
        doel = self.map / "out"
        uit = koppelingen.cameratools_rapport(pad, doel)
        self.assertEqual(uit["aantal"], 1)
        with (doel / "camerarapport.csv").open(encoding="utf-8") as stream:
            rijen = list(csv.DictReader(stream))
        self.assertEqual(rijen[0]["clip"], "C001.MP4")
        self.assertEqual(rijen[0]["camera"], "A-cam")
        self.assertEqual(rijen[0]["tijdcode"], "01:00:00:00")

    def test_cameratools_weigert_een_ontbrekend_rapport(self) -> None:
        with self.assertRaises(FileNotFoundError):
            koppelingen.cameratools_rapport(self.map / "nee.csv", self.map / "out")


class OverzichtTest(unittest.TestCase):
    def test_beschrijf_noemt_elke_functie(self) -> None:
        tekst = koppelingen.beschrijf()
        for _, _, functie in koppelingen.OPTIES:
            self.assertIn(functie, tekst)

    def test_optie_228_staat_er_niet_bij(self) -> None:
        nummers = {nummer for nummer, _, _ in koppelingen.OPTIES}
        self.assertNotIn(228, nummers)
        self.assertEqual(len(koppelingen.OPTIES), 15)


if __name__ == "__main__":
    unittest.main()
