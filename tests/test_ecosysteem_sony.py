"""Tests voor het Sony-camera-ecosysteem (500-boek groep AJ, opties 681-700).

Er wordt met een nagemáákte Sony-kaartmap gewerkt (``tempfile``): de juiste mappen
(``XDROOT``, ``PRIVATE/M4ROOT``), mediabestanden met de juiste sample-entry in de kop,
en een echte ``NonRealTimeMeta``-clip-XML met de velden die de functies opzoeken. Zo
wordt bewezen dat de functies werkelijk in het materiaal kijken. Elke functie wordt
zowel op het goede geval als op het ontbrekende geval getoetst: ontbreken de gegevens,
dan moet de uitkomst met zoveel woorden zeggen dat iets niet vast te stellen is — en
nooit een waarde verzinnen.
"""
from __future__ import annotations

import tempfile
import unittest
from pathlib import Path

from inname import ecosysteem_sony
from inname.ecosysteem_sony import (
    NOG_NA_TE_GAAN,
    OPTIES,
    SONY_KAARTFAMILIES,
    beoordeel_ruis,
    bewaar_menuprofiel,
    bewaar_sony_tijdcode,
    beschrijf,
    herken_beeldstijlen,
    herken_log_opnames,
    herken_sony_profielen,
    herken_vertraging,
    koppel_audiosporen,
    label_sensorformaat,
    lees_glasgegevens,
    lees_objectiefgegevens,
    noteer_sony_firmware,
    proxy_bij_inname,
    scheid_sony_bodies,
    signaleer_updates,
    sony_archiefprofiel,
    sony_naar_montage,
    splits_xavc_formaten,
    twee_kaartslots,
    uitleesprofiel,
)

XML_KOP = '<?xml version="1.0" encoding="UTF-8"?>\n'
XML_NS = 'urn:schemas-professionalDisc:nonRealTimeMeta:ver.2.20'

# De standaardvelden van een volledige Sony-clip-XML. Tests kunnen velden weglaten of
# leegmaken om het ontbrekende geval na te bootsen.
STANDAARD = {
    "gamma": "S-Log3",
    "primaires": "S-Gamut3.Cine",
    "model": "ILCE-7SM3",
    "serie": "1234567",
    "firmware": "2.00",
    "datum": "2026-06-01T10:00:00+02:00",
    "tijdcode": "01:02:03:04",
    "breedte": "3840",
    "hoogte": "2160",
    "iso": "6400",
    "lens": "FE 24-70mm F2.8 GM",
    "lens_serie": "ABC12345",
    "brandw": "35mm",
    "pp": "S-Cinetone",
    "scene": "SC001",
    "kanalen": "4",
    "vertraging": "",
}


def clip_xml(**velden) -> str:
    """Bouw een Sony ``NonRealTimeMeta``-clip-XML met de meegegeven velden."""
    waarden = dict(STANDAARD)
    waarden.update(velden)
    items = []
    if waarden["gamma"]:
        items.append(f'<Item name="CaptureGammaEquation" value="{waarden["gamma"]}"/>')
    if waarden["primaires"]:
        items.append(f'<Item name="CaptureColorPrimaries" value="{waarden["primaires"]}"/>')
    if waarden["iso"]:
        items.append(f'<Item name="ISOSensitivity" value="{waarden["iso"]}"/>')
    if waarden["pp"]:
        items.append(f'<Item name="PictureProfile" value="{waarden["pp"]}"/>')
    if waarden["scene"]:
        items.append(f'<Item name="SceneNo" value="{waarden["scene"]}"/>')
    if waarden["kanalen"]:
        items.append(f'<Item name="AudioNumChannels" value="{waarden["kanalen"]}"/>')
    if waarden["breedte"]:
        items.append(f'<Item name="CaptureWidth" value="{waarden["breedte"]}"/>')
    if waarden["hoogte"]:
        items.append(f'<Item name="CaptureHeight" value="{waarden["hoogte"]}"/>')
    if waarden["tijdcode"]:
        items.append(f'<Item name="Timecode" value="{waarden["tijdcode"]}"/>')
    if waarden["vertraging"]:
        items.append('<Item name="SAndQMode" value="'
                     + str(waarden["vertraging"]).replace("&", "&amp;") + '"/>')
    lens = ""
    if waarden["lens"] or waarden["brandw"]:
        lens = ("<Lens>"
                + (f'<LensModelName value="{waarden["lens"]}"/>' if waarden["lens"] else "")
                + (f'<LensSerialNumber value="{waarden["lens_serie"]}"/>'
                   if waarden["lens_serie"] else "")
                + (f'<FocalLength value="{waarden["brandw"]}"/>' if waarden["brandw"] else "")
                + "</Lens>")
    datum = f'<CreationDate value="{waarden["datum"]}"/>' if waarden["datum"] else ""
    return (XML_KOP
            + f'<NonRealTimeMeta xmlns="{XML_NS}">'
            + datum
            + '<Duration value="120"/>'
            + lens
            + f'<Device manufacturer="Sony" modelName="{waarden["model"]}" '
              f'serialNo="{waarden["serie"]}" firmwareVersion="{waarden["firmware"]}"/>'
            + '<AcquisitionRecord><Group name="CameraUnitMetadataSet">'
            + "".join(items)
            + "</Group></AcquisitionRecord></NonRealTimeMeta>")


def schrijf(pad: Path, inhoud) -> Path:
    """Schrijf een bestand (maakt de mappen aan die nodig zijn)."""
    pad.parent.mkdir(parents=True, exist_ok=True)
    if isinstance(inhoud, bytes):
        pad.write_bytes(inhoud)
    else:
        pad.write_text(inhoud, encoding="utf-8")
    return pad


def maak_kaart(wortel: Path, *, met_xml: bool = True, **velden) -> Path:
    """Een nagemáákte Sony XAVC-kaart onder ``wortel`` met één clip en zijn XML."""
    basis = wortel / "kaart"
    clip = schrijf(basis / "PRIVATE" / "M4ROOT" / "CLIP" / "C0001.MP4",
                   b"\x00\x00\x00\x18ftypmp42" + b"\x00" * 200 + b"avc1" + b"\x00" * 32)
    if met_xml:
        schrijf(clip.with_suffix(".XML"), clip_xml(**velden))
    return basis


def lege_map(wortel: Path) -> Path:
    """Een map met alleen een nietszeggend bestand: geen Sony-materiaal."""
    basis = wortel / "leeg"
    schrijf(basis / "notitie.txt", "geen sony-materiaal")
    return basis


class KaartOpzet(unittest.TestCase):
    def setUp(self) -> None:
        self.tmp = tempfile.TemporaryDirectory()
        self.wortel = Path(self.tmp.name)

    def tearDown(self) -> None:
        self.tmp.cleanup()


class ProfielenTest(KaartOpzet):
    def test_profiel_wordt_herkend(self) -> None:
        uit = herken_sony_profielen(maak_kaart(self.wortel))
        self.assertEqual(uit["status"], "gevonden")
        self.assertIn("S-Log3", uit["profielen"][0]["profiel"])
        self.assertIn("S-Gamut3.Cine", uit["profielen"][0]["profiel"])
        self.assertTrue(uit["bron"])

    def test_zonder_gamma_niet_vast_te_stellen(self) -> None:
        kaart = maak_kaart(self.wortel, met_xml=True, gamma="", primaires="")
        uit = herken_sony_profielen(kaart)
        self.assertEqual(uit["status"], "niet vast te stellen")
        self.assertTrue(uit["reden"])

    def test_zonder_xml_niet_vast_te_stellen(self) -> None:
        uit = herken_sony_profielen(lege_map(self.wortel))
        self.assertEqual(uit["status"], "niet vast te stellen")
        self.assertTrue(uit["reden"])


class SplitsenTest(KaartOpzet):
    def _kaart(self) -> Path:
        basis = self.wortel / "kaart"
        schrijf(basis / "XDROOT" / "CLIP" / "C0001.MXF", b"\x06\x0e\x2b\x34" + b"\x00" * 64)
        schrijf(basis / "PRIVATE" / "M4ROOT" / "CLIP" / "C0002.MP4",
                b"\x00\x00\x00\x18ftypmp42" + b"avc1" + b"\x00" * 32)
        schrijf(basis / "PRIVATE" / "M4ROOT" / "CLIP" / "C0003.MP4",
                b"\x00\x00\x00\x18ftypmp42" + b"hvc1" + b"\x00" * 32)
        return basis

    def test_varianten_gesplitst(self) -> None:
        uit = splits_xavc_formaten(self._kaart())
        varianten = " ".join(uit["varianten"])
        self.assertIn("MXF in XDROOT", varianten)
        self.assertIn("XAVC S", varianten)
        self.assertIn("XAVC HS", varianten)

    def test_bestandslijst_wordt_ook_aanvaard(self) -> None:
        kaart = self._kaart()
        paden = [kaart / "PRIVATE" / "M4ROOT" / "CLIP" / "C0002.MP4"]
        uit = splits_xavc_formaten(paden)
        self.assertIn("XAVC S", " ".join(uit["varianten"]))

    def test_geen_media_niet_vast_te_stellen(self) -> None:
        uit = splits_xavc_formaten(lege_map(self.wortel))
        self.assertEqual(uit["status"], "niet vast te stellen")
        self.assertTrue(uit["reden"])


class KaartslotsTest(KaartOpzet):
    def test_gelijke_slots(self) -> None:
        a = self.wortel / "slotA"
        b = self.wortel / "slotB"
        for basis in (a, b):
            schrijf(basis / "XDROOT" / "CLIP" / "C0001.MXF", b"x")
        uit = twee_kaartslots(a, b)
        self.assertTrue(uit["gelijk"])
        self.assertEqual(uit["alleen_in_a"], [])

    def test_verschillende_slots(self) -> None:
        a = self.wortel / "slotA"
        b = self.wortel / "slotB"
        schrijf(a / "XDROOT" / "CLIP" / "C0001.MXF", b"x")
        schrijf(b / "XDROOT" / "CLIP" / "C0002.MXF", b"x")
        uit = twee_kaartslots(a, b)
        self.assertFalse(uit["gelijk"])
        self.assertTrue(uit["alleen_in_a"] and uit["alleen_in_b"])

    def test_lege_slots_niet_vast_te_stellen(self) -> None:
        a = self.wortel / "leeg-a"
        b = self.wortel / "leeg-b"
        a.mkdir()
        b.mkdir()
        uit = twee_kaartslots(a, b)
        self.assertEqual(uit["status"], "niet vast te stellen")


class TijdcodeTest(KaartOpzet):
    def test_tijdcode_en_datum_bewaard(self) -> None:
        uit = bewaar_sony_tijdcode(maak_kaart(self.wortel))
        self.assertEqual(uit["status"], "gevonden")
        self.assertEqual(uit["clips"][0]["tijdcode"], "01:02:03:04")
        self.assertIn("2026-06-01", uit["clips"][0]["datum"])

    def test_zonder_tijdcode_niet_vast_te_stellen(self) -> None:
        kaart = maak_kaart(self.wortel, met_xml=True, tijdcode="", datum="")
        uit = bewaar_sony_tijdcode(kaart)
        self.assertEqual(uit["status"], "niet vast te stellen")
        self.assertTrue(uit["reden"])

    def test_zonder_xml_niet_vast_te_stellen(self) -> None:
        uit = bewaar_sony_tijdcode(lege_map(self.wortel))
        self.assertEqual(uit["status"], "niet vast te stellen")


class ObjectiefTest(KaartOpzet):
    def test_objectief_gelezen(self) -> None:
        uit = lees_objectiefgegevens(maak_kaart(self.wortel))
        self.assertEqual(uit["status"], "gevonden")
        self.assertEqual(uit["clips"][0]["objectief"], "FE 24-70mm F2.8 GM")

    def test_zonder_objectief_niet_vast_te_stellen(self) -> None:
        kaart = maak_kaart(self.wortel, met_xml=True, lens="", brandw="")
        uit = lees_objectiefgegevens(kaart)
        self.assertEqual(uit["status"], "niet vast te stellen")
        self.assertTrue(uit["reden"])


class MenuprofielTest(KaartOpzet):
    def test_meegegeven_instellingen_worden_bewaard(self) -> None:
        uit = bewaar_menuprofiel(maak_kaart(self.wortel),
                                 {"sluitertijd": "1/50", "ND": "aan"})
        self.assertEqual(uit["status"], "gevonden")
        self.assertEqual(uit["profiel"]["sluitertijd"], "1/50")

    def test_zonder_instellingen_en_zonder_veld_niet_vast_te_stellen(self) -> None:
        kaart = maak_kaart(self.wortel, met_xml=True, gamma="", pp="")
        uit = bewaar_menuprofiel(kaart)
        self.assertEqual(uit["status"], "niet vast te stellen")
        self.assertTrue(uit["reden"])


class LogTest(KaartOpzet):
    def test_slog_wordt_als_log_gemarkeerd(self) -> None:
        uit = herken_log_opnames(maak_kaart(self.wortel))
        self.assertEqual(uit["status"], "gevonden")
        self.assertEqual(uit["aantal_log"], 1)

    def test_geen_log(self) -> None:
        uit = herken_log_opnames(maak_kaart(self.wortel, met_xml=True, gamma="BT.709"))
        self.assertEqual(uit["geen_log"][0]["gamma"], "BT.709 (standaard)")
        self.assertEqual(uit["aantal_log"], 0)

    def test_zonder_gamma_niet_vast_te_stellen(self) -> None:
        uit = herken_log_opnames(maak_kaart(self.wortel, met_xml=True, gamma=""))
        self.assertEqual(uit["status"], "niet vast te stellen")


class AudiosporenTest(KaartOpzet):
    def test_kanalen_en_scene_gekoppeld(self) -> None:
        uit = koppel_audiosporen(maak_kaart(self.wortel))
        self.assertEqual(uit["status"], "gevonden")
        self.assertIn("SC001", uit["per_scene"])

    def test_zonder_kanalen_niet_vast_te_stellen(self) -> None:
        uit = koppel_audiosporen(maak_kaart(self.wortel, met_xml=True, kanalen=""))
        self.assertEqual(uit["status"], "gevonden")  # scène is er nog wel
        self.assertTrue(uit["zonder_kanalen"])

    def test_zonder_xml_niet_vast_te_stellen(self) -> None:
        uit = koppel_audiosporen(lege_map(self.wortel))
        self.assertEqual(uit["status"], "niet vast te stellen")


class ProxyTest(KaartOpzet):
    def test_proxy_gekoppeld(self) -> None:
        basis = self.wortel / "kaart"
        schrijf(basis / "PRIVATE" / "M4ROOT" / "CLIP" / "C0002.MP4", b"beeld")
        schrijf(basis / "PRIVATE" / "M4ROOT" / "SUB" / "C0002S01.MP4", b"proxy")
        uit = proxy_bij_inname(basis)
        self.assertEqual(uit["status"], "gevonden")
        self.assertEqual(uit["koppels"][0]["proxy"], "C0002S01.MP4")

    def test_zonder_proxy_niet_vast_te_stellen(self) -> None:
        basis = self.wortel / "kaart"
        schrijf(basis / "PRIVATE" / "M4ROOT" / "CLIP" / "C0002.MP4", b"beeld")
        uit = proxy_bij_inname(basis)
        self.assertEqual(uit["status"], "niet vast te stellen")
        self.assertTrue(uit["reden"])


class FirmwareTest(KaartOpzet):
    def test_firmware_genoteerd(self) -> None:
        uit = noteer_sony_firmware(maak_kaart(self.wortel))
        self.assertEqual(uit["status"], "gevonden")
        self.assertEqual(uit["apparaten"][0]["firmware"], "2.00")

    def test_zonder_firmware_niet_vast_te_stellen(self) -> None:
        uit = noteer_sony_firmware(maak_kaart(self.wortel, met_xml=True, firmware=""))
        self.assertEqual(uit["status"], "niet vast te stellen")
        self.assertTrue(uit["reden"])


class SensorformaatTest(KaartOpzet):
    def test_afmetingen_gelabeld(self) -> None:
        uit = label_sensorformaat(maak_kaart(self.wortel))
        self.assertEqual(uit["status"], "gevonden")
        self.assertEqual(uit["clips"][0]["label"], "3840×2160")
        self.assertEqual(uit["clips"][0]["volledig_of_uitsnede"], "niet vast te stellen")

    def test_zonder_afmetingen_niet_vast_te_stellen(self) -> None:
        uit = label_sensorformaat(maak_kaart(self.wortel, met_xml=True, breedte="", hoogte=""))
        self.assertEqual(uit["status"], "niet vast te stellen")


class BeeldstijlTest(KaartOpzet):
    def test_scinetone_herkend(self) -> None:
        uit = herken_beeldstijlen(maak_kaart(self.wortel))
        self.assertEqual(uit["status"], "gevonden")
        self.assertEqual(uit["clips"][0]["beeldstijl"], "S-Cinetone")

    def test_zonder_stijl_niet_vast_te_stellen(self) -> None:
        uit = herken_beeldstijlen(maak_kaart(self.wortel, met_xml=True, pp=""))
        self.assertEqual(uit["status"], "niet vast te stellen")


class BodiesTest(KaartOpzet):
    def test_body_gescheiden_op_model(self) -> None:
        uit = scheid_sony_bodies(maak_kaart(self.wortel))
        self.assertEqual(uit["status"], "gevonden")
        self.assertIn("ILCE-7SM3", uit["per_body"])

    def test_zonder_model_onder_onbekend(self) -> None:
        uit = scheid_sony_bodies(maak_kaart(self.wortel, met_xml=True, model=""))
        self.assertIn("onbekend", uit["per_body"])
        self.assertTrue(uit["onbekend"])


class VertragingTest(KaartOpzet):
    def test_vertraging_herkend(self) -> None:
        uit = herken_vertraging(maak_kaart(self.wortel, met_xml=True, vertraging="S&Q 120fps"))
        self.assertEqual(uit["status"], "gevonden")
        self.assertEqual(uit["vertraagd"][0]["waarde"], "S&Q 120fps")

    def test_zonder_vertragingsveld_niet_vast_te_stellen(self) -> None:
        uit = herken_vertraging(maak_kaart(self.wortel, met_xml=True, vertraging=""))
        self.assertEqual(uit["status"], "niet vast te stellen")
        self.assertTrue(uit["reden"])


class RuisTest(KaartOpzet):
    def test_hoge_iso_gemeld(self) -> None:
        uit = beoordeel_ruis(maak_kaart(self.wortel))
        self.assertEqual(uit["status"], "gevonden")
        self.assertTrue(uit["hoog"])

    def test_lage_iso_niet_hoog(self) -> None:
        uit = beoordeel_ruis(maak_kaart(self.wortel, met_xml=True, iso="800"))
        self.assertEqual(uit["hoog"], [])

    def test_zonder_iso_niet_vast_te_stellen(self) -> None:
        uit = beoordeel_ruis(maak_kaart(self.wortel, met_xml=True, iso=""))
        self.assertEqual(uit["status"], "niet vast te stellen")


class GlasTest(KaartOpzet):
    def test_objectief_vastgelegd(self) -> None:
        uit = lees_glasgegevens(maak_kaart(self.wortel))
        self.assertEqual(uit["status"], "gevonden")
        self.assertEqual(uit["aantal"], 1)

    def test_zonder_objectief_niet_vast_te_stellen(self) -> None:
        uit = lees_glasgegevens(maak_kaart(self.wortel, met_xml=True, lens=""))
        self.assertEqual(uit["status"], "niet vast te stellen")


class UpdatesTest(KaartOpzet):
    def test_update_gemeld_met_versietabel(self) -> None:
        uit = signaleer_updates(maak_kaart(self.wortel), {"ILCE-7SM3": "3.00"})
        self.assertEqual(uit["status"], "gevonden")
        self.assertEqual(uit["updates"][0]["nieuwste"], "3.00")

    def test_zonder_versietabel_niet_vast_te_stellen(self) -> None:
        uit = signaleer_updates(maak_kaart(self.wortel))
        self.assertEqual(uit["status"], "niet vast te stellen")
        self.assertTrue(uit["reden"])


class UitleesprofielTest(KaartOpzet):
    def test_profiel_uit_de_kaart(self) -> None:
        uit = uitleesprofiel(maak_kaart(self.wortel))
        self.assertEqual(uit["status"], "gevonden")
        self.assertIn("m4root", uit["mappen"])

    def test_profiel_uit_het_model(self) -> None:
        uit = uitleesprofiel(model="ILCE-7SM3")
        self.assertEqual(uit["status"], "gevonden")
        self.assertIn("M4ROOT", " ".join(uit["families"]))

    def test_onbekend_model_zonder_kaart_niet_vast_te_stellen(self) -> None:
        uit = uitleesprofiel(model="onbekend-x")
        self.assertEqual(uit["status"], "niet vast te stellen")
        self.assertTrue(uit["reden"])


class MontageTest(KaartOpzet):
    def test_stappen_per_programma(self) -> None:
        uit = sony_naar_montage(maak_kaart(self.wortel), "resolve")
        self.assertEqual(uit["status"], "gevonden")
        self.assertIn("Media Pool", " ".join(uit["stappen"]))

    def test_onbekend_programma_algemene_werkwijze(self) -> None:
        uit = sony_naar_montage(maak_kaart(self.wortel), "onbekend-programma")
        self.assertEqual(uit["status"], "gevonden")
        self.assertTrue(uit["reden"])

    def test_zonder_media_niet_vast_te_stellen(self) -> None:
        uit = sony_naar_montage(lege_map(self.wortel), "resolve")
        self.assertEqual(uit["status"], "niet vast te stellen")


class ArchiefTest(KaartOpzet):
    def test_archiefprofiel_met_termijn(self) -> None:
        uit = sony_archiefprofiel(maak_kaart(self.wortel), "10 jaar")
        self.assertEqual(uit["status"], "gevonden")
        self.assertEqual(uit["bewaartermijn"], "10 jaar")
        self.assertTrue(uit["xml_aanwezig"])

    def test_zonder_termijn_niet_vast_te_stellen(self) -> None:
        uit = sony_archiefprofiel(maak_kaart(self.wortel))
        self.assertEqual(uit["bewaartermijn"], None)
        self.assertTrue(uit["reden"])

    def test_zonder_materiaal_niet_vast_te_stellen(self) -> None:
        leeg = self.wortel / "echt-leeg"
        leeg.mkdir()
        uit = sony_archiefprofiel(leeg)
        self.assertEqual(uit["status"], "niet vast te stellen")


class OptietabelTest(unittest.TestCase):
    def test_twintig_opties_681_tot_700(self) -> None:
        self.assertEqual(len(OPTIES), 20)
        self.assertEqual([rij[0] for rij in OPTIES], list(range(681, 701)))

    def test_elke_functie_is_een_echte_functie(self) -> None:
        for _nummer, _titel, functie in OPTIES:
            self.assertTrue(callable(getattr(ecosysteem_sony, functie)),
                            f"{functie} is geen echte functie")

    def test_beschrijf_noemt_alles(self) -> None:
        tekst = beschrijf()
        for _nummer, _titel, functie in OPTIES:
            self.assertIn(functie, tekst)
        self.assertIn("Nog na te gaan", tekst)

    def test_kaartfamilies_hebben_iets_om_aan_te_herkennen(self) -> None:
        for familie in SONY_KAARTFAMILIES:
            self.assertTrue(familie["mappen"])
            self.assertTrue(familie["extensies"])

    def test_nog_na_te_gaan_heeft_altijd_een_reden(self) -> None:
        for punt in NOG_NA_TE_GAAN:
            self.assertTrue(punt["onderwerp"])
            self.assertTrue(punt["waarom"])


if __name__ == "__main__":
    unittest.main()
