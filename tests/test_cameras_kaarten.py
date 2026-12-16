"""Tests voor groep A (250-boek 1-19): camera's en kaarten."""
from __future__ import annotations

import tempfile
import unittest
from datetime import date, datetime
from pathlib import Path

from inname import cameras_kaarten
from inname.cameras_kaarten import Kaartgeschiedenis, Kaartserienummers


class CameraprofielenTest(unittest.TestCase):
    """1 — de vaste instellingen en de verwachte mapstructuur per merk."""

    def test_profiel_van_een_bekend_merk(self) -> None:
        profiel = cameras_kaarten.cameraprofiel("ARRI", "ALEXA 35")
        self.assertEqual(profiel["codec"], "ProRes 4444 XQ")
        self.assertIn("arri", profiel["mappen"])

    def test_zonder_model_geeft_het_eerste_profiel_van_het_merk(self) -> None:
        profiel = cameras_kaarten.cameraprofiel("sony")
        self.assertEqual(profiel["merk"], "Sony")
        self.assertEqual(profiel["model"], "FX6")

    def test_onbekend_merk_weigert(self) -> None:
        with self.assertRaises(cameras_kaarten.KaartError):
            cameras_kaarten.cameraprofiel("OnbekendMerk")

    def test_mapstructuur_wordt_getoetst(self) -> None:
        profiel = cameras_kaarten.cameraprofiel("Canon")
        uit = cameras_kaarten.toets_mapstructuur(profiel, {"dcim", "xfvc"})
        self.assertIn("dcim", uit["gevonden"])
        self.assertFalse(uit["compleet"])
        self.assertIn("contents", uit["ontbreekt"])

    def test_complete_mapstructuur_is_compleet(self) -> None:
        profiel = cameras_kaarten.cameraprofiel("GoPro")
        uit = cameras_kaarten.toets_mapstructuur(profiel, {"dcim/100gopro"})
        self.assertTrue(uit["compleet"])


class KaarttypeTest(unittest.TestCase):
    """2 — het kaarttype herkennen en de leesroute kiezen."""

    def test_volume_verraadt_het_type(self) -> None:
        uit = cameras_kaarten.kaarttype(volume="SXS-64GB")
        self.assertEqual(uit["kaarttype"], "SxS")
        self.assertIn("SxS", uit["leesroute"])

    def test_mappen_en_extensies_wijzen_sxs_aan(self) -> None:
        uit = cameras_kaarten.kaarttype(mappen={"xdroot"}, bestanden=["clip.mxf"])
        self.assertEqual(uit["kaarttype"], "SxS")

    def test_onbekende_kaart_geeft_het_veilige_advies(self) -> None:
        uit = cameras_kaarten.kaarttype()
        self.assertEqual(uit["kaarttype"], "")
        self.assertEqual(uit["zekerheid"], "onbekend")
        self.assertIn("universele", uit["tekst"])

    def test_kaarttype_uit_map_leest_de_kaart_zelf(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            map_ = Path(tmp)
            (map_ / "dcim" / "100media").mkdir(parents=True)
            (map_ / "dcim" / "100media" / "clip0001.mp4").write_bytes(b"\x00" * 4)
            uit = cameras_kaarten.kaarttype_uit_map(map_)
            self.assertEqual(uit["kaarttype"], "SD")
            self.assertIn("leesroute", uit)


class KaartsetTest(unittest.TestCase):
    """3 — de A- en B-kaart van één camera als set innemen en koppelen."""

    def test_complete_set_van_een_camera(self) -> None:
        uit = cameras_kaarten.kaartset([
            {"camera": "CAM-A", "kaart_id": "C1", "rol": "A", "clips": ["a1", "a2"]},
            {"camera": "CAM-A", "kaart_id": "C2", "rol": "B", "clips": ["b1"]},
        ])
        self.assertTrue(uit["per_camera"]["CAM-A"]["volledig"])
        self.assertEqual(uit["onvolledig"], [])

    def test_een_halve_set_wordt_gemeld(self) -> None:
        uit = cameras_kaarten.kaartset([
            {"camera": "CAM-B", "kaart_id": "C3", "rol": "A", "clips": ["x"]},
        ])
        self.assertFalse(uit["per_camera"]["CAM-B"]["volledig"])
        self.assertIn("CAM-B", uit["onvolledig"])

    def test_dezelfde_clip_op_beide_kaarten_is_een_overlap(self) -> None:
        uit = cameras_kaarten.kaartset([
            {"camera": "CAM-A", "kaart_id": "C1", "rol": "A", "clips": ["dubbel", "a2"]},
            {"camera": "CAM-A", "kaart_id": "C2", "rol": "B", "clips": ["dubbel", "b1"]},
        ])
        self.assertEqual(uit["per_camera"]["CAM-A"]["overlap"], ["dubbel"])


class KaartserienummersTest(unittest.TestCase):
    """4 — het serienummer van de kaart vastleggen voor het terugvinden."""

    def setUp(self) -> None:
        self.map = Path(tempfile.mkdtemp())
        self.register = Kaartserienummers(self.map / "kaarten.jsonl")

    def test_serienummer_wordt_vastgelegd_en_teruggevonden(self) -> None:
        self.register.vastleggen(kaart_id="CARD1", serienummer="SN-12345",
                                 camera="FX6", nu=datetime(2026, 12, 16, 9, 0))
        self.assertEqual(self.register.serienummer_van("CARD1"), "SN-12345")

    def test_dezelfde_kaart_wordt_herkend(self) -> None:
        self.register.vastleggen(kaart_id="CARD1", serienummer="SN-12345")
        uit = self.register.vergelijk(kaart_id="CARD1", serienummer="SN-12345")
        self.assertTrue(uit["gelijk"])

    def test_een_andere_kaart_onder_hetzelfde_id_wordt_gemeld(self) -> None:
        self.register.vastleggen(kaart_id="CARD1", serienummer="SN-12345")
        uit = self.register.vergelijk(kaart_id="CARD1", serienummer="SN-99999")
        self.assertFalse(uit["gelijk"])
        self.assertIn("andere kaart", uit["tekst"])

    def test_onbekend_id_geeft_geen_oordeel(self) -> None:
        uit = self.register.vergelijk(kaart_id="NIEUW", serienummer="SN-1")
        self.assertIsNone(uit["gelijk"])


class FormaatcontroleTest(unittest.TestCase):
    """5 — waarschuwen als een kaart afwijkend geformatteerd is."""

    def test_kloppende_koppen_geven_geen_afwijking(self) -> None:
        uit = cameras_kaarten.formaatcontrole([
            {"naam": "clip.mov", "kop": b"\x00\x00\x00\x18ftypqt  "},
            {"naam": "geluid.wav", "kop": b"RIFF\x00\x00\x00\x00WAVE"},
        ])
        self.assertTrue(uit["schoon"])
        self.assertEqual(len(uit["ok"]), 2)

    def test_een_verkeerde_kop_wordt_afgekeurd(self) -> None:
        uit = cameras_kaarten.formaatcontrole([
            {"naam": "stuk.wav", "kop": b"XXXX-rommel"},
        ])
        self.assertFalse(uit["schoon"])
        self.assertEqual(uit["afwijkingen"][0]["naam"], "stuk.wav")

    def test_onbekende_en_ongecontroleerde_bestanden(self) -> None:
        uit = cameras_kaarten.formaatcontrole([
            {"naam": "iets.zzz", "kop": b"abc"},
            {"naam": "clip.mov"},
        ])
        self.assertIn("iets.zzz", uit["onbekend"])
        self.assertIn("clip.mov", uit["ongecontroleerd"])


class KaartgeschiedenisTest(unittest.TestCase):
    """6 — per kaart-ID wanneer en hoe vaak hij eerder is ingenomen."""

    def setUp(self) -> None:
        self.map = Path(tempfile.mkdtemp())
        self.geschiedenis = Kaartgeschiedenis(self.map / "historie.jsonl")

    def test_aantal_en_momenten(self) -> None:
        self.geschiedenis.noteer(kaart_id="CARD1", camera="FX6",
                                 nu=datetime(2026, 12, 14, 9, 0))
        self.geschiedenis.noteer(kaart_id="CARD1", camera="FX6",
                                 nu=datetime(2026, 12, 16, 9, 0))
        uit = self.geschiedenis.samenvatting("CARD1")
        self.assertEqual(uit["aantal"], 2)
        self.assertEqual(uit["eerste"], "2026-12-14T09:00:00")
        self.assertEqual(uit["laatste"], "2026-12-16T09:00:00")

    def test_onbekende_kaart_geeft_nul(self) -> None:
        uit = self.geschiedenis.samenvatting("ONBEKEND")
        self.assertEqual(uit["aantal"], 0)
        self.assertIn("niet eerder", uit["tekst"])

    def test_meerdere_cameras_worden_getoond(self) -> None:
        self.geschiedenis.noteer(kaart_id="C2", camera="FX6")
        self.geschiedenis.noteer(kaart_id="C2", camera="ALEXA")
        self.assertEqual(self.geschiedenis.samenvatting("C2")["cameras"], ["ALEXA", "FX6"])


class VerlorenBestandenTest(unittest.TestCase):
    """7 — bestanden buiten de standaardmappen alsnog vinden."""

    def test_bestand_buiten_de_standaardmap_wordt_gemeld(self) -> None:
        uit = cameras_kaarten.verloren_bestanden(
            ["dcim/100/clip.mov", "losse/opname.mov"],
            standaardmappen={"dcim"})
        self.assertEqual(uit["buiten_standaard"], ["losse/opname.mov"])

    def test_de_kaart_tegen_het_manifest_leggen(self) -> None:
        uit = cameras_kaarten.verloren_bestanden(
            ["dcim/a.mov", "dcim/b.mov"],
            standaardmappen={"dcim"},
            manifest=["dcim/a.mov", "dcim/c.mov"])
        self.assertEqual(uit["niet_in_manifest"], ["dcim/b.mov"])
        self.assertEqual(uit["niet_op_kaart"], ["dcim/c.mov"])

    def test_alles_in_orde_geeft_een_rustige_tekst(self) -> None:
        uit = cameras_kaarten.verloren_bestanden(["dcim/a.mov"],
                                                 standaardmappen={"dcim"},
                                                 manifest=["dcim/a.mov"])
        self.assertIn("klopt", uit["tekst"])


class DubbeleOpnamenTest(unittest.TestCase):
    """8 — clips met overlappende tijdcode als vermoedelijk dubbel."""

    def test_overlappende_clips_worden_verdacht(self) -> None:
        uit = cameras_kaarten.dubbele_opnamen([
            {"naam": "A", "start_tc": "00:00:00:00", "eind_tc": "00:00:10:00"},
            {"naam": "B", "start_tc": "00:00:05:00", "eind_tc": "00:00:15:00"},
        ])
        self.assertTrue(uit["verdacht"])
        self.assertEqual(uit["overlap"][0]["eerste"], "A")
        self.assertEqual(uit["overlap"][0]["overlap_seconden"], 5.0)

    def test_clips_na_elkaar_zijn_niet_verdacht(self) -> None:
        uit = cameras_kaarten.dubbele_opnamen([
            {"naam": "A", "start_tc": "00:00:00:00", "eind_tc": "00:00:05:00"},
            {"naam": "B", "start_tc": "00:00:05:00", "eind_tc": "00:00:10:00"},
        ])
        self.assertFalse(uit["verdacht"])

    def test_een_clip_zonder_tijdcode_weigert(self) -> None:
        with self.assertRaises(cameras_kaarten.KaartError):
            cameras_kaarten.dubbele_opnamen([{"naam": "A", "start_tc": "geen"}])


class ClipnummerControleTest(unittest.TestCase):
    """9 — gaten in de clipnummering melden."""

    def test_gat_in_de_nummering(self) -> None:
        uit = cameras_kaarten.clipnummer_controle(["A001C001", "A001C003"])
        self.assertEqual(uit["gaten"], [2])
        self.assertFalse(uit["compleet"])

    def test_sluitende_nummering(self) -> None:
        uit = cameras_kaarten.clipnummer_controle(["C001", "C002", "C003"])
        self.assertEqual(uit["gaten"], [])
        self.assertTrue(uit["compleet"])

    def test_dubbele_nummers_worden_gemeld(self) -> None:
        uit = cameras_kaarten.clipnummer_controle([1, 2, 2, 3])
        self.assertEqual(uit["dubbel"], [2])


class KlokafwijkingTest(unittest.TestCase):
    """10 — het verschil tussen cameratijd en werkelijke tijd."""

    def test_camera_loopt_voor(self) -> None:
        uit = cameras_kaarten.klokafwijking("10:00:05", "10:00:00")
        self.assertEqual(uit["verschil_seconden"], 5)
        self.assertEqual(uit["richting"], "voor")

    def test_camera_loopt_achter(self) -> None:
        uit = cameras_kaarten.klokafwijking("09:59:50", "10:00:00")
        self.assertEqual(uit["verschil_seconden"], -10)
        self.assertEqual(uit["richting"], "achter")

    def test_rond_middernacht_wordt_netjes_opgevangen(self) -> None:
        uit = cameras_kaarten.klokafwijking("00:00:02", "23:59:58")
        self.assertEqual(uit["verschil_seconden"], 4)

    def test_een_geen_tijd_weigert(self) -> None:
        with self.assertRaises(cameras_kaarten.KaartError):
            cameras_kaarten.klokafwijking("morgen", "10:00:00")


class RawEnProxyTest(unittest.TestCase):
    """11 — RAW en proxy uit elkaar houden."""

    def test_proxy_wordt_aan_raw_gekoppeld(self) -> None:
        uit = cameras_kaarten.raw_en_proxy(["clip1.braw", "clip1.lrv", "lees.txt"])
        self.assertEqual(uit["raw"], ["clip1.braw"])
        self.assertEqual(uit["proxy"], ["clip1.lrv"])
        self.assertEqual(uit["koppels"][0]["raw"], "clip1.braw")
        self.assertTrue(uit["schrijft_proxies"])

    def test_raw_zonder_proxy_wordt_gemeld(self) -> None:
        uit = cameras_kaarten.raw_en_proxy(["clip2.braw"])
        self.assertEqual(uit["zonder_proxy"], ["clip2.braw"])
        self.assertFalse(uit["schrijft_proxies"])


class AudioApparatenTest(unittest.TestCase):
    """12 — externe audiorecorders als aparte bron innemen."""

    def test_groeperen_per_apparaat(self) -> None:
        uit = cameras_kaarten.audiobronnen([
            {"naam": "S001T01.wav", "apparaat": "Sound Devices 833", "grootte": 100},
            {"naam": "S001T02.wav", "apparaat": "Sound Devices 833", "grootte": 200},
            {"naam": "clip.mov", "apparaat": "FX6"},
        ])
        self.assertEqual(uit["aantal_apparaten"], 1)
        self.assertEqual(uit["per_apparaat"]["Sound Devices 833"]["aantal"], 2)
        self.assertEqual(uit["per_apparaat"]["Sound Devices 833"]["bytes"], 300)

    def test_zonder_geluid_geeft_een_rustige_tekst(self) -> None:
        uit = cameras_kaarten.audiobronnen(["clip.mov"])
        self.assertIn("Geen externe", uit["tekst"])


class DroneProfielenTest(unittest.TestCase):
    """13 — afwijkende mapstructuren van drones en actioncams herkennen."""

    def test_dji_structuur_wordt_herkend(self) -> None:
        uit = cameras_kaarten.drone_actioncam_profiel(
            mappen={"dcim/100media"}, bestanden=["dji_0001.mp4"])
        self.assertEqual(uit["profiel"], "DJI")
        self.assertTrue(uit["herkend"])
        self.assertIn("teller", uit["bijzonderheid"])

    def test_gopro_structuur_wordt_herkend(self) -> None:
        uit = cameras_kaarten.drone_actioncam_profiel(bestanden=["GOPR0042.MP4", "GH010042.MP4"])
        self.assertEqual(uit["profiel"], "GoPro")

    def test_onbekende_structuur_zegt_dat(self) -> None:
        uit = cameras_kaarten.drone_actioncam_profiel(bestanden=["iets.bin"])
        self.assertFalse(uit["herkend"])


class TweeLezersTest(unittest.TestCase):
    """14 — dezelfde kaart via een tweede lezer nalezen en vergelijken."""

    def test_twee_gelijke_lezers_zijn_goed(self) -> None:
        uit = cameras_kaarten.twee_lezers(
            {"naam": "lezer-1", "bestanden": {"a.mov": 100, "b.mov": 200}},
            {"naam": "lezer-2", "bestanden": {"a.mov": 100, "b.mov": 200}})
        self.assertTrue(uit["gelijk"])

    def test_een_ontbrekend_bestand_wordt_gemeld(self) -> None:
        uit = cameras_kaarten.twee_lezers(
            {"naam": "lezer-1", "bestanden": {"a.mov": 100, "b.mov": 200}},
            {"naam": "lezer-2", "bestanden": {"a.mov": 100}})
        self.assertFalse(uit["gelijk"])
        self.assertEqual(uit["alleen_in_a"], ["b.mov"])

    def test_een_grootteverschil_wordt_gemeld(self) -> None:
        uit = cameras_kaarten.twee_lezers(
            {"naam": "1", "bestanden": {"a.mov": 100}},
            {"naam": "2", "bestanden": {"a.mov": 99}})
        self.assertEqual(uit["grootteverschil"][0]["naam"], "a.mov")


class UitsluitlijstTest(unittest.TestCase):
    """15 — wat een camera altijd meestuurt maar wat je nooit nodig hebt."""

    def test_bekende_uitsluitlijst(self) -> None:
        uit = cameras_kaarten.uitsluitlijst("GoPro")
        self.assertTrue(uit["bekend"])
        self.assertIn(".lrv", uit["patronen"])

    def test_onbekend_merk_zegt_dat(self) -> None:
        uit = cameras_kaarten.uitsluitlijst("Onbekend")
        self.assertFalse(uit["bekend"])

    def test_uitsluiting_scheidt_overslaan_van_behouden(self) -> None:
        uit = cameras_kaarten.pas_uitsluiting_toe(
            "GoPro", ["clip.MP4", "clip.LRV", "gopro/misc/iets.bin"])
        self.assertIn("clip.LRV", uit["overslaan"])
        self.assertIn("clip.MP4", uit["behouden"])


class DoelstructuurTest(unittest.TestCase):
    """16 — de cameranaam als mapniveau in de structuur."""

    def test_pad_bevat_klant_productie_datum_camera_en_kaart(self) -> None:
        uit = cameras_kaarten.doelstructuur(
            klant="Omroep", productie="Serie X", datum="2026-12-16",
            camera="FX6-A", kaartnummer=4, rol="B")
        self.assertEqual(uit["pad"], "Omroep/Serie X/2026-12-16/FX6-A/004-B")

    def test_een_geen_datum_weigert(self) -> None:
        with self.assertRaises(cameras_kaarten.KaartError):
            cameras_kaarten.doelstructuur(klant="K", productie="P", datum="gisteren",
                                          camera="C", kaartnummer=1)

    def test_datum_uit_een_datum_object(self) -> None:
        uit = cameras_kaarten.doelstructuur(klant="K", productie="P",
                                            datum=date(2026, 1, 2), camera="C",
                                            kaartnummer=1)
        self.assertEqual(uit["datum"], "2026-01-02")


class FirmwareTest(unittest.TestCase):
    """17 — de firmwareversie uit de metadata, of eerlijk zeggen dat het niet kan."""

    def test_firmware_wordt_gevonden(self) -> None:
        uit = cameras_kaarten.firmware_uit_metadata({"firmware": "2.10"})
        self.assertEqual(uit["firmware"], "2.10")

    def test_zonder_firmware_verzint_niets(self) -> None:
        uit = cameras_kaarten.firmware_uit_metadata({"iso": 800})
        self.assertIsNone(uit["firmware"])
        self.assertIn("niet te bepalen", uit["tekst"])


class OpnamelocatieTest(unittest.TestCase):
    """18 — GPS- of locatiegegevens uit de metadata in het rapport."""

    def test_locatie_wordt_leesbaar_gemaakt(self) -> None:
        uit = cameras_kaarten.opnamelocatie({"gps_lat": 52.0907, "gps_lon": 5.1214,
                                             "gps_alt": 12})
        self.assertTrue(uit["geldig"])
        self.assertIn("N", uit["locatie"])
        self.assertIn("O", uit["locatie"])

    def test_zuid_en_west_geven_de_juiste_letters(self) -> None:
        uit = cameras_kaarten.opnamelocatie({"gps_lat": -33.9, "gps_lon": -18.4})
        self.assertIn("Z", uit["locatie"])
        self.assertIn("W", uit["locatie"])

    def test_zonder_locatie_zegt_het_dat(self) -> None:
        uit = cameras_kaarten.opnamelocatie({})
        self.assertFalse(uit["geldig"])
        self.assertIn("Geen locatiegegevens", uit["tekst"])

    def test_ongeldige_coordinaten_worden_geweigerd(self) -> None:
        uit = cameras_kaarten.opnamelocatie({"gps_lat": 200, "gps_lon": 5})
        self.assertFalse(uit["geldig"])


class WisselKaartTest(unittest.TestCase):
    """19 — een nieuwe kaart op een draaidag doorlopend nummeren."""

    def test_verder_tellen_na_de_vorige(self) -> None:
        uit = cameras_kaarten.wissel_kaart("Serie X", [1, 2], camera="FX6-A")
        self.assertEqual(uit["nummer"], 3)
        self.assertIn("doorlopend", uit["tekst"])

    def test_eerste_kaart_van_de_dag_begint_bij_een(self) -> None:
        uit = cameras_kaarten.wissel_kaart("Serie X", [])
        self.assertEqual(uit["nummer"], 1)
        self.assertIn("eerste kaart", uit["tekst"])


class BeschrijfTest(unittest.TestCase):
    def test_beschrijf_toont_alle_negentien_opties(self) -> None:
        tekst = cameras_kaarten.beschrijf()
        for optie in range(1, 20):
            self.assertIn(str(optie), tekst)
        self.assertEqual(len(cameras_kaarten.OPTIES), 19)

    def test_elke_optie_heeft_een_functienaam(self) -> None:
        for nummer, titel, functie in cameras_kaarten.OPTIES:
            self.assertTrue(titel)
            doel = functie.split(".")[0]
            self.assertTrue(hasattr(cameras_kaarten, doel), f"{functie} bestaat niet")

    def test_beschrijf_noemt_profielen_en_kaarttypes(self) -> None:
        tekst = cameras_kaarten.beschrijf()
        self.assertIn("Cameraprofielen", tekst)
        self.assertIn("Kaarttypes", tekst)


if __name__ == "__main__":
    unittest.main()
