"""Tests voor het Panasonic-camera-ecosysteem (500-boek 721-740).

Er wordt met een nagemáákte P2-kaartmap gewerkt: een map ``CONTENTS`` met de zes vaste
mappen, een ``LASTCLIP.TXT`` ernaast en per clip een beschrijving ``CLIP/<id>.XML`` met
de velden die Panasonic erin zet. Zo wordt bewezen dat de functies echt in de kaart-
structuur en de bestandskoppen kijken en niet gokken. Van elke functie wordt zowel het
goede geval (de kaart klopt) als het ontbrekende geval (veld of map er niet) beproefd.
"""
from __future__ import annotations

import tempfile
import unittest
from pathlib import Path

from inname import ecosysteem_panasonic as pana
from inname.ecosysteem_panasonic import (
    NOG_NA_TE_GAAN,
    OPTIES,
    archiefprofiel,
    audiosporen_koppelen,
    beeldstijlen_herkennen,
    bewaar_tijdcode,
    firmware_noteren,
    firmware_updates_melden,
    herken_panasonic_profielen,
    herken_vlog,
    kaarten_spiegelen,
    lensgegevens,
    lenzen_wisselwerking,
    lichte_versies,
    meerdere_bodies,
    menuprofiel_bewaren,
    menuprofiel_lezen,
    naar_montage,
    ruisbeoordeling,
    sensorformaat_labelen,
    speciale_opnamestanden,
    uitleesprofiel,
    vertraagde_beelden,
)

# Een nagemáákte P2-clipbeschrijving met de velden die de functies lezen.
CLIP_XML_MET_PROFIEL = """<?xml version="1.0" encoding="UTF-8" standalone="no"?>
<P2Main xmlns="urn:schemas-Professional-Plug-in:P2:ClipMetadata:v3.1">
  <ClipContent>
    <ClipName>0009E7</ClipName>
    <Duration>1500</Duration>
    <EssenceList>
      <Video>
        <Codec>AVC-I_100</Codec>
        <ActiveLine>1080</ActiveLine>
        <ActivePixel>1920</ActivePixel>
        <BitDepth>10</BitDepth>
        <FrameRate>25p</FrameRate>
        <TimecodeType>NonDrop</TimecodeType>
        <StartTimecode>10:02:34:16</StartTimecode>
      </Video>
      <Audio><Channel>4</Channel><SamplingRate>48000</SamplingRate></Audio>
    </EssenceList>
    <ClipMetadata>
      <UserClipName>A001C003</UserClipName>
      <Access><CreationDate>2024-06-14T10:43:43+01:00</CreationDate></Access>
      <Device><Manufacturer>Panasonic</Manufacturer><ModelName>DC-GH5M2</ModelName></Device>
    </ClipMetadata>
  </ClipContent>
  <UserArea><AcquisitionMetadata>
    <CameraUnitMetadata>
      <ISOSensitivity>800</ISOSensitivity>
      <Gamma><CaptureGamma>V-LogL</CaptureGamma></Gamma>
      <Gamut><CaptureGamut>V-Gamut</CaptureGamut></Gamut>
      <LensModel>S-R2060</LensModel>
    </CameraUnitMetadata>
  </AcquisitionMetadata></UserArea>
</P2Main>"""

# Een tweede clip: hoge ISO, gewone gamma (Cinelike D als benaderende stijlnaam), lang-GOP.
CLIP_XML_HOOG_ISO = """<P2Main>
  <ClipContent>
    <ClipName>0009E8</ClipName>
    <EssenceList><Video><Codec>H265_420_LongGOP</Codec>
      <FrameRate>50p</FrameRate><RecordingFrameRate>100p</RecordingFrameRate>
      <StartTimecode>11:00:00:00</StartTimecode></Video></EssenceList>
    <ClipMetadata><Device><ModelName>DC-S5M2</ModelName></Device>
      <DataSource>SHOOTING</DataSource></ClipMetadata>
  </ClipContent>
  <UserArea><AcquisitionMetadata><CameraUnitMetadata>
    <ISOSensitivity>6400</ISOSensitivity>
    <Gamma><CaptureGamma>Cinelike D</CaptureGamma></Gamma>
    <LensModel>S-R2060</LensModel>
  </CameraUnitMetadata></AcquisitionMetadata></UserArea>
</P2Main>"""


class KaartBasis(unittest.TestCase):
    """Bouwt een tijdelijke P2-kaartmap en ruimt die weer op."""

    def setUp(self) -> None:
        self.tmp = tempfile.TemporaryDirectory()
        self.kaart = Path(self.tmp.name)
        self.contents = self.kaart / "CONTENTS"
        for deel in ("VIDEO", "AUDIO", "CLIP", "ICON", "PROXY", "VOICE"):
            (self.contents / deel).mkdir(parents=True)
        (self.kaart / "LASTCLIP.TXT").write_text("0009E8\n1.0\n3\n", encoding="utf-8")

    def tearDown(self) -> None:
        self.tmp.cleanup()

    def _schrijf_clip(self, clip_id: str, xml: str) -> None:
        (self.contents / "CLIP" / f"{clip_id}.XML").write_text(xml, encoding="utf-8")

    def _lege_kaart(self) -> Path:
        leeg = self.kaart / "leeg"
        leeg.mkdir()
        return leeg


class PanasonicHerkennenTest(KaartBasis):
    def test_herkent_p2_kaartstructuur(self) -> None:
        waar, wereld, bewijs = pana._is_panasonic_kaart(self.kaart)
        self.assertTrue(waar)
        self.assertEqual(wereld, "p2")
        self.assertTrue(bewijs)

    def test_herkent_geen_panasonic_op_lege_map(self) -> None:
        waar, wereld, bewijs = pana._is_panasonic_kaart(self._lege_kaart())
        self.assertFalse(waar)
        self.assertEqual(wereld, "")

    def test_herkent_lumix_dcim_map(self) -> None:
        lumix = self.kaart / "lumix"
        (lumix / "DCIM" / "100_PANA").mkdir(parents=True)
        waar, wereld, _ = pana._is_panasonic_kaart(lumix)
        self.assertTrue(waar)
        self.assertEqual(wereld, "lumix")


class ProfielEnVlogTest(KaartBasis):
    def test_profiel_met_model_en_gamma(self) -> None:
        self._schrijf_clip("0009E7", CLIP_XML_MET_PROFIEL)
        uit = herken_panasonic_profielen(self.kaart)
        self.assertEqual(uit["status"], "herkend")
        self.assertEqual(uit["profielen"][0]["model"], "DC-GH5M2")
        self.assertEqual(uit["profielen"][0]["gamma"], "V-LogL")

    def test_profiel_zonder_beschrijving_is_onbekend(self) -> None:
        uit = herken_panasonic_profielen(self.kaart)
        self.assertEqual(uit["status"], "geen_beschrijving")
        self.assertEqual(uit["profielen"], [])

    def test_profiel_op_niet_panasonic_kaart(self) -> None:
        uit = herken_panasonic_profielen(self._lege_kaart())
        self.assertEqual(uit["status"], "geen_panasonic")

    def test_vlog_wordt_gemarkeerd(self) -> None:
        self._schrijf_clip("0009E7", CLIP_XML_MET_PROFIEL)
        uit = herken_vlog(self.kaart)
        self.assertEqual(uit["status"], "vlog")
        self.assertEqual(uit["vlog"][0]["clip_id"], "0009E7")
        self.assertIn("V-Log L", uit["vlog"][0]["curve"])

    def test_gewone_curve_is_geen_vlog(self) -> None:
        self._schrijf_clip("0009E8", CLIP_XML_HOOG_ISO)
        uit = herken_vlog(self.kaart)
        self.assertEqual(uit["status"], "geen_vlog")
        self.assertEqual(uit["gewoon"][0]["gamma"], "Cinelike D")

    def test_vlog_zonder_veld_is_onbekend(self) -> None:
        self._schrijf_clip("0009E7", "<P2Main><ClipContent><ClipName>0009E7</ClipName>"
                                     "</ClipContent></P2Main>")
        uit = herken_vlog(self.kaart)
        self.assertEqual(uit["status"], "onbekend")


class TijdcodeEnAudioTest(KaartBasis):
    def test_tijdcode_en_datum_bewaard(self) -> None:
        self._schrijf_clip("0009E7", CLIP_XML_MET_PROFIEL)
        uit = bewaar_tijdcode(self.kaart)
        self.assertEqual(uit["status"], "bewaard")
        self.assertEqual(uit["clips"][0]["start_tijdcode"], "10:02:34:16")
        self.assertEqual(uit["clips"][0]["tijdcode_soort"], "NonDrop")

    def test_geen_tijdcodeveld(self) -> None:
        self._schrijf_clip("0009E7", "<P2Main><ClipName>0009E7</ClipName></P2Main>")
        uit = bewaar_tijdcode(self.kaart)
        self.assertEqual(uit["status"], "geen_tijdcode")

    def test_audiosporen_gekoppeld_per_clip(self) -> None:
        (self.contents / "AUDIO" / "0009E700.MXF").write_bytes(b"\x06\x0e\x2b\x34")
        (self.contents / "AUDIO" / "0009E701.MXF").write_bytes(b"\x06\x0e\x2b\x34")
        (self.contents / "AUDIO" / "0009E800.MXF").write_bytes(b"\x06\x0e\x2b\x34")
        uit = audiosporen_koppelen(self.kaart)
        self.assertEqual(uit["status"], "gekoppeld")
        self.assertEqual(len(uit["sporen_per_clip"]["0009E7"]), 2)
        self.assertEqual(uit["aantal_clips"], 2)

    def test_geen_audiosporen(self) -> None:
        uit = audiosporen_koppelen(self.kaart)
        self.assertEqual(uit["status"], "geen_audio")


class SpiegelEnMenuTest(unittest.TestCase):
    def test_gespiegelde_kaarten_kloppen(self) -> None:
        uit = kaarten_spiegelen(["0009E7", "0009E8"], ["0009E7", "0009E8"])
        self.assertEqual(uit["status"], "gespiegeld")
        self.assertEqual(uit["beide"], ["0009E7", "0009E8"])

    def test_spiegel_met_verschil(self) -> None:
        uit = kaarten_spiegelen(["0009E7"], ["0009E8"])
        self.assertEqual(uit["status"], "verschil")
        self.assertEqual(uit["alleen_a"], ["0009E7"])
        self.assertEqual(uit["alleen_b"], ["0009E8"])

    def test_menuprofiel_bewaren_en_lezen(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            pad = Path(tmp) / "profielen.jsonl"
            bewaard = menuprofiel_bewaren(pad, "DC-GH5M2", {"gamma": "V-LogL"})
            self.assertEqual(bewaard["status"], "bewaard")
            terug = menuprofiel_lezen(pad, "DC-GH5M2")
            self.assertEqual(terug["status"], "gevonden")
            self.assertEqual(terug["instellingen"]["gamma"], "V-LogL")

    def test_menuprofiel_zonder_model_geweigerd(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            uit = menuprofiel_bewaren(Path(tmp) / "p.jsonl", "  ", {"gamma": "x"})
            self.assertEqual(uit["status"], "geweigerd")

    def test_menuprofiel_zonder_instellingen_geweigerd(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            uit = menuprofiel_bewaren(Path(tmp) / "p.jsonl", "GH5", {})
            self.assertEqual(uit["status"], "geweigerd")

    def test_menuprofiel_niet_gevonden(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            uit = menuprofiel_lezen(Path(tmp) / "leeg.jsonl", "GH5")
            self.assertEqual(uit["status"], "niet_gevonden")


class ProxyEnLensTest(KaartBasis):
    def test_lichte_versie_gekoppeld_aan_origineel(self) -> None:
        (self.contents / "VIDEO" / "0009E7.MXF").write_bytes(b"\x06\x0e\x2b\x34")
        (self.contents / "PROXY" / "0009E7.MP4").write_bytes(b"\x00\x00\x00\x18ftyp")
        uit = lichte_versies(self.kaart)
        self.assertEqual(uit["status"], "gekoppeld")
        self.assertEqual(uit["koppels"][0]["clip_id"], "0009E7")

    def test_proxy_zonder_origineel_blijft_apart(self) -> None:
        (self.contents / "PROXY" / "0009E9.MP4").write_bytes(b"\x00\x00\x00\x18ftyp")
        uit = lichte_versies(self.kaart)
        self.assertEqual(uit["zonder_origineel"], ["0009E9.MP4"])

    def test_geen_proxy(self) -> None:
        uit = lichte_versies(self.kaart)
        self.assertEqual(uit["status"], "geen_proxy")

    def test_lensgegevens_per_clip(self) -> None:
        self._schrijf_clip("0009E7", CLIP_XML_MET_PROFIEL)
        uit = lensgegevens(self.kaart)
        self.assertEqual(uit["status"], "gevonden")
        self.assertEqual(uit["lenzen"][0]["lens"], "S-R2060")

    def test_lensgegevens_niet_gevonden(self) -> None:
        self._schrijf_clip("0009E7", "<P2Main><ClipName>0009E7</ClipName></P2Main>")
        uit = lensgegevens(self.kaart)
        self.assertEqual(uit["status"], "niet_gevonden")

    def test_lenzen_wisselwerking_groepeert(self) -> None:
        self._schrijf_clip("0009E7", CLIP_XML_MET_PROFIEL)
        self._schrijf_clip("0009E8", CLIP_XML_HOOG_ISO)
        uit = lenzen_wisselwerking(self.kaart)
        self.assertEqual(uit["status"], "gevolgd")
        self.assertIn("S-R2060", uit["lenzen"])


class FirmwareEnVertragingTest(KaartBasis):
    def test_firmware_vastgelegd(self) -> None:
        self._schrijf_clip("0009E7",
                           "<P2Main><Device><ModelName>GH5</ModelName>"
                           "<FirmwareVersion>2.7</FirmwareVersion></Device></P2Main>")
        uit = firmware_noteren(self.kaart)
        self.assertEqual(uit["status"], "vastgelegd")
        self.assertEqual(uit["clips"][0]["firmware"], "2.7")

    def test_firmware_niet_gevonden(self) -> None:
        self._schrijf_clip("0009E7", CLIP_XML_MET_PROFIEL)
        uit = firmware_noteren(self.kaart)
        self.assertEqual(uit["status"], "niet_gevonden")

    def test_vertraagde_opname_herkend(self) -> None:
        self._schrijf_clip("0009E8", CLIP_XML_HOOG_ISO)  # 50p weergave, 100p opname
        uit = vertraagde_beelden(self.kaart)
        self.assertEqual(uit["status"], "vertraagd")
        self.assertEqual(uit["vertraagd"][0]["clip_id"], "0009E8")

    def test_gewone_opname_is_niet_vertraagd(self) -> None:
        self._schrijf_clip("0009E7", CLIP_XML_MET_PROFIEL)
        uit = vertraagde_beelden(self.kaart)
        self.assertEqual(uit["status"], "geen_vertraging")

    def test_firmware_updates_met_lijst(self) -> None:
        uit = firmware_updates_melden("GH5", "2.7", ["2.6", "2.7", "2.8", "2.9"])
        self.assertEqual(uit["status"], "update_beschikbaar")
        self.assertEqual(uit["nieuwer"], ["2.8", "2.9"])

    def test_firmware_updates_zonder_lijst(self) -> None:
        uit = firmware_updates_melden("GH5", "2.7", [])
        self.assertEqual(uit["status"], "geen_lijst")
        self.assertIn("updatelijst", uit["reden"])


class RasterEnBodyTest(KaartBasis):
    def test_sensorformaat_gelabeld(self) -> None:
        self._schrijf_clip("0009E7", CLIP_XML_MET_PROFIEL)
        uit = sensorformaat_labelen(self.kaart)
        self.assertEqual(uit["status"], "gelabeld")
        self.assertIn("Full HD", uit["clips"][0]["raster"])

    def test_sensorformaat_zonder_veld(self) -> None:
        self._schrijf_clip("0009E7", "<P2Main><ClipName>0009E7</ClipName></P2Main>")
        uit = sensorformaat_labelen(self.kaart)
        self.assertEqual(uit["status"], "niet_gevonden")

    def test_meerdere_body_scheiden(self) -> None:
        self._schrijf_clip("0009E7", CLIP_XML_MET_PROFIEL)
        self._schrijf_clip("0009E8", CLIP_XML_HOOG_ISO)
        uit = meerdere_bodies(self.kaart)
        self.assertEqual(uit["status"], "gescheiden")
        self.assertIn("DC-GH5M2", uit["per_model"])
        self.assertIn("DC-S5M2", uit["per_model"])

    def test_ruisbeoordeling_hoog(self) -> None:
        self._schrijf_clip("0009E8", CLIP_XML_HOOG_ISO)  # ISO 6400
        uit = ruisbeoordeling(self.kaart)
        self.assertEqual(uit["status"], "te_beoordelen")
        self.assertEqual(uit["te_beoordelen"][0]["iso"], "6400")

    def test_ruisbeoordeling_rustig(self) -> None:
        self._schrijf_clip("0009E7", CLIP_XML_MET_PROFIEL)  # ISO 800
        uit = ruisbeoordeling(self.kaart)
        self.assertEqual(uit["status"], "rustig")


class StijlEnStandTest(KaartBasis):
    def test_beeldstijl_vlog_wordt_logbehandeling(self) -> None:
        self._schrijf_clip("0009E7", CLIP_XML_MET_PROFIEL)
        uit = beeldstijlen_herkennen(self.kaart)
        self.assertEqual(uit["status"], "herkend")
        stijl = next(iter(uit["per_stijl"].values()))
        self.assertIn("logaritmisch", stijl["behandeling"])

    def test_beeldstijl_zonder_veld(self) -> None:
        self._schrijf_clip("0009E7", "<P2Main><ClipName>0009E7</ClipName></P2Main>")
        uit = beeldstijlen_herkennen(self.kaart)
        self.assertEqual(uit["status"], "niet_gevonden")

    def test_speciale_opnamestanden_longgop_en_voice(self) -> None:
        self._schrijf_clip("0009E8", CLIP_XML_HOOG_ISO)  # H265 long-GOP
        uit = speciale_opnamestanden(self.kaart)
        self.assertEqual(uit["status"], "bijzonder")
        redenen = " ".join(r for b in uit["bijzonder"] for r in b["redenen"])
        self.assertIn("long-GOP", redenen)
        self.assertIn("VOICE", redenen)

    def test_speciale_opnamestanden_gewoon(self) -> None:
        # Verwijder de (lege) VOICE-map zodat er geen losse spraakopname is.
        (self.contents / "VOICE").rmdir()
        self._schrijf_clip("0009E7", CLIP_XML_MET_PROFIEL)
        uit = speciale_opnamestanden(self.kaart)
        self.assertEqual(uit["status"], "gewoon")


class UitleesEnArchiefTest(KaartBasis):
    def test_uitleesprofiel_p2(self) -> None:
        uit = uitleesprofiel("VariCam 35")
        self.assertEqual(uit["wereld"], "p2")
        self.assertEqual(uit["mappen"][0], "clip")

    def test_uitleesprofiel_lumix(self) -> None:
        uit = uitleesprofiel("Lumix DC-GH5M2")
        self.assertEqual(uit["wereld"], "lumix")

    def test_uitleesprofiel_onbekend_veilig(self) -> None:
        uit = uitleesprofiel("")
        self.assertEqual(uit["wereld"], "onbekend (veilig: P2-indeling)")

    def test_archiefprofiel_p2(self) -> None:
        uit = archiefprofiel(self.kaart)
        self.assertEqual(uit["status"], "gekozen")
        self.assertEqual(uit["wereld"], "p2")
        self.assertGreater(uit["bewaar_jaren"], 0)

    def test_archiefprofiel_geen_panasonic(self) -> None:
        uit = archiefprofiel(self._lege_kaart())
        self.assertEqual(uit["status"], "geen_panasonic")

    def test_naar_montage_maakt_plan(self) -> None:
        (self.contents / "VIDEO" / "0009E7.MXF").write_bytes(b"\x06\x0e\x2b\x34")
        (self.contents / "AUDIO" / "0009E700.MXF").write_bytes(b"\x06\x0e\x2b\x34")
        self._schrijf_clip("0009E7", CLIP_XML_MET_PROFIEL)
        uit = naar_montage(self.kaart, "/montage/project")
        self.assertEqual(uit["status"], "plan")
        self.assertGreaterEqual(uit["aantal_clips"], 1)
        self.assertTrue(all("0009E7" in p["naar"] for p in uit["plan"]))

    def test_naar_montage_leeg(self) -> None:
        uit = naar_montage(self._lege_kaart(), "/montage")
        self.assertEqual(uit["status"], "leeg")


class OptiesTest(unittest.TestCase):
    def test_optietabel_heeft_twintig_rijen(self) -> None:
        self.assertEqual(len(OPTIES), 20)
        nummers = [rij[0] for rij in OPTIES]
        self.assertEqual(nummers, list(range(721, 741)))

    def test_elke_optie_wijst_naar_een_echte_functie(self) -> None:
        for nummer, titel, functie in OPTIES:
            self.assertTrue(titel, f"optie {nummer} zonder titel")
            self.assertTrue(callable(getattr(pana, functie)),
                            f"optie {nummer}: {functie} is geen functie")

    def test_beschrijf_noemt_de_opties_en_de_bijzonderheden(self) -> None:
        tekst = pana.beschrijf()
        self.assertIn("721", tekst)
        self.assertIn("740", tekst)
        self.assertIn("herken_vlog", tekst)
        self.assertIn("Nog na te gaan", tekst)

    def test_nog_na_te_gaan_noemt_de_logcurve_en_geen_verzonnen_waarden(self) -> None:
        onderwerpen = " ".join(p["onderwerp"] for p in NOG_NA_TE_GAAN)
        self.assertIn("V-Log", onderwerpen)
        # Elk punt heeft een reden; een lege reden mag er niet tussen zitten.
        for punt in NOG_NA_TE_GAAN:
            self.assertTrue(punt["waarom"], f"punt zonder reden: {punt['onderwerp']}")

    def test_geen_verzonnen_smpte_ul_in_de_module(self) -> None:
        # Deze module mag geen SMPTE-UL bevatten; die horen in formaten_sony.py.
        bron = Path(pana.__file__).read_text(encoding="utf-8")
        self.assertNotIn("060e2b34", bron.lower())


if __name__ == "__main__":
    unittest.main()
