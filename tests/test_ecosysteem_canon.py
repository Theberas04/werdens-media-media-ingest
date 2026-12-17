"""Tests voor groep AK (1000-boek 701–720): het Canon-camera-ecosysteem.

Er wordt met een nagemáákte Canon-kaartmap in een tijdelijke map gewerkt: de echte
topmappen (DCIM, CRM, XFVC, CONTENTS, MISC), een ``.crm`` met de juiste
``ftyp``/``CNCV``-kop, een CR3-foto als lokkertje, en een metadata-XML. Zo wordt
bewezen dat de functies echt naar de kaart en de bestandskop kijken en niet gokken.
Van elke optie wordt zowel het goede als het ontbrekende geval getoetst.
"""
from __future__ import annotations

import struct
import tempfile
import unittest
from pathlib import Path

from inname import ecosysteem_canon
from inname.ecosysteem_canon import (
    CANON_PROFIELEN,
    NOG_NA_TE_GAAN,
    OPTIES,
    Canonfout,
    canon_archief,
    canon_audiosporen,
    canon_beeldstijlen,
    canon_bodies,
    canon_cinema_raw,
    canon_clog,
    canon_dubbele_kaarten,
    canon_dual_gain,
    canon_firmware,
    canon_lichtmeting,
    canon_menuprofiel,
    canon_naar_montage,
    canon_objectiefgegevens,
    canon_profiel,
    canon_ruisbeoordeling,
    canon_sensorformaat,
    canon_tijdcode,
    canon_uitleesprofiel,
    canon_updates,
    canon_vertraagd,
    beschrijf,
    is_cinema_raw,
    lees_canon_kaart,
)

# De kop van een echt CRM-bestand: ftyp-box met het merk 'crx ', en de CNCV-regel
# 'CanonCRM...' in de privé-uuid-box onder moov (bron: lclevy/canon_cr3).
CRM_MERK = b"crx "
CRM_CNCV = b"CanonCRM0001/02.09.00/00.00.00"
FOTO_CNCV = b"CanonCR3_001/00.10.00/00.00.00"
UUID_CANON = bytes.fromhex("85c0b687820f11e08111f4ce462b6a48")


def _maak_crm(cncv: bytes = CRM_CNCV) -> bytes:
    """Een nagemáákt Cinema RAW Light-bestand met de juiste kop."""
    kop = (struct.pack(">I", 24) + b"ftyp" + CRM_MERK + struct.pack(">I", 1)
           + b"crx " + b"isom")
    moov = struct.pack(">I", 0x2A80) + b"moov" + struct.pack(">I", 0x20) + b"uuid" + UUID_CANON
    cncv_box = struct.pack(">I", 0x26) + b"CNCV" + cncv.ljust(30, b"\x00")
    return kop + moov + cncv_box + b"\x00" * 32


def _maak_mp4() -> bytes:
    """Een gewoon MP4-bestand (ftyp met merk mp42) — geen Canon-RAW."""
    return struct.pack(">I", 24) + b"ftyp" + b"mp42" + struct.pack(">I", 0) + b"mp42isom"


META_XML = """<?xml version="1.0" encoding="UTF-8"?>
<CanonMeta>
  <Model>EOS C70</Model>
  <Firmware>1.0.5</Firmware>
  <Gamma>Canon Log 3</Gamma>
  <ISO>3200</ISO>
  <LensModel>RF24-70mm F2.8 L IS USM</LensModel>
  <FocalLength>35</FocalLength>
  <Aperture>2.8</Aperture>
  <ShutterSpeed>1/50</ShutterSpeed>
</CanonMeta>
"""


class KaartTest(unittest.TestCase):
    """Basis met een nagemáákte Canon-kaart in een tijdelijke map."""

    def setUp(self) -> None:
        self.tmp = tempfile.TemporaryDirectory()
        self.map = Path(self.tmp.name)
        self.leeg = self.map / "leeg"
        self.leeg.mkdir()

    def tearDown(self) -> None:
        self.tmp.cleanup()

    def _schrijf(self, rel: str, inhoud: bytes) -> Path:
        pad = self.map / rel
        pad.parent.mkdir(parents=True, exist_ok=True)
        pad.write_bytes(inhoud)
        return pad

    def _bouw_kaart(self) -> None:
        """Zet een complete, nagebootste Canon EOS R + XF-kaart neer."""
        # Nieuwere EOS R-structuur.
        self._schrijf("CRM/REEL_0001/A001C001_CANON.CRM", _maak_crm())
        self._schrijf("CRM/REEL_0001/A001C001.XML", META_XML.encode("utf-8"))
        self._schrijf("XFVC/REEL_0001/MVI_0001.MP4", _maak_mp4())
        self._schrijf("DCIM/100CANON/IMG_0001.CR3", _maak_crm(FOTO_CNCV))
        self._schrijf("MISC/CANONMSC/MENU.DAT", b"\x00" * 16)
        # Oudere XF-structuur onder CONTENTS.
        self._schrijf("CONTENTS/CLIPS001/INDEX.MIF", b"MIF" + b"\x00" * 32)
        for staart in (".MXF", ".XML", ".CIF", ".CPF", ".THM", ".SIF"):
            self._schrijf(f"CONTENTS/CLIPS001/AA0001/AA0001{staart}", b"\x00" * 16)


class OptietabelTest(KaartTest):
    def test_er_zijn_twintig_opties_701_tot_720(self) -> None:
        nummers = [nummer for nummer, _, _ in OPTIES]
        self.assertEqual(nummers, list(range(701, 721)))

    def test_elke_functie_in_de_optietabel_bestaat(self) -> None:
        for _, _, functie in OPTIES:
            self.assertTrue(hasattr(ecosysteem_canon, functie), functie)

    def test_beschrijf_toont_de_opties_en_de_modellen(self) -> None:
        tekst = beschrijf()
        self.assertIn("Canon-camera-ecosysteem", tekst)
        self.assertIn("canon_cinema_raw", tekst)
        self.assertIn("EOS C70", tekst)
        for punt in NOG_NA_TE_GAAN:
            self.assertIn(punt["onderwerp"], tekst)


class CinemaRawKopTest(KaartTest):
    def test_echte_crm_is_cinema_raw(self) -> None:
        echt, bewijs = is_cinema_raw(_maak_crm())
        self.assertTrue(echt)
        self.assertIn("CanonCRM", bewijs)

    def test_cr3_foto_met_zelfde_merk_is_geen_film(self) -> None:
        echt, bewijs = is_cinema_raw(_maak_crm(FOTO_CNCV))
        self.assertFalse(echt)
        self.assertIn("CanonCR3", bewijs)

    def test_gewoon_mp4_is_geen_cinema_raw(self) -> None:
        echt, _ = is_cinema_raw(_maak_mp4())
        self.assertFalse(echt)

    def test_lege_kop_is_geen_cinema_raw(self) -> None:
        echt, _ = is_cinema_raw(b"")
        self.assertFalse(echt)


class KaartLezenTest(KaartTest):
    def test_lees_canon_kaart_herkent_de_structuur(self) -> None:
        self._bouw_kaart()
        kaart = lees_canon_kaart(self.map)
        self.assertEqual(kaart["crm"], ["CRM/REEL_0001/A001C001_CANON.CRM"])
        self.assertIn("CONTENTS/CLIPS001/INDEX.MIF", kaart["index"])
        self.assertIn("misc/canonmsc", kaart["mappen"])

    def test_ontbrekende_map_geeft_een_fout(self) -> None:
        with self.assertRaises(Canonfout):
            lees_canon_kaart(self.map / "bestaat-niet")


class Optie701Test(KaartTest):
    def test_bekend_model_levert_het_profiel(self) -> None:
        uit = canon_profiel("EOS C70")
        self.assertTrue(uit["gevonden"])
        self.assertEqual(uit["model"], "EOS C70")
        self.assertIn("Super 35", uit["profiel"]["sensor"])

    def test_onbekend_model_verzint_niets(self) -> None:
        uit = canon_profiel("Nikon Z9")
        self.assertFalse(uit["gevonden"])
        self.assertIn("geen bekend Canon-model", uit["tekst"])

    def test_model_wordt_uit_de_xml_gelezen(self) -> None:
        self._schrijf("MISC/meta.xml", META_XML.encode("utf-8"))
        uit = canon_profiel(bron=self.map)
        self.assertTrue(uit["gevonden"])
        self.assertEqual(uit["model"], "EOS C70")


class Optie702Test(KaartTest):
    def test_cinema_raw_wordt_herkend(self) -> None:
        self._bouw_kaart()
        uit = canon_cinema_raw(self.map)
        self.assertEqual(uit["aantal"], 1)
        self.assertIn("Cinema RAW Light", uit["raw"][0]["bewijs"])

    def test_zonder_crm_geen_raw(self) -> None:
        uit = canon_cinema_raw(self.leeg)
        self.assertEqual(uit["aantal"], 0)
        self.assertIn("Geen .crm", uit["tekst"])

    def test_een_cr3_in_de_crm_map_wordt_afgekeurd(self) -> None:
        self._schrijf("CRM/REEL_0001/IMG_0001.CRM", _maak_crm(FOTO_CNCV))
        uit = canon_cinema_raw(self.map)
        self.assertEqual(uit["aantal"], 0)
        self.assertEqual(len(uit["afgekeurd"]), 1)


class Optie703Test(KaartTest):
    def test_tijdcode_en_datum_worden_bewaard(self) -> None:
        uit = canon_tijdcode({"timecode": "10:00:00:00", "datum": "2026-12-17"})
        self.assertEqual(uit["tijdcode"], "10:00:00:00")
        self.assertTrue(uit["compleet"])

    def test_zonder_velden_niets_vastgelegd(self) -> None:
        uit = canon_tijdcode({})
        self.assertIsNone(uit["tijdcode"])
        self.assertIn("Geen tijdcode", uit["tekst"])


class Optie704Test(KaartTest):
    def test_aanvullen_wat_alleen_op_een_kaart_staat(self) -> None:
        uit = canon_dubbele_kaarten(["C001", "C002"], {"clips": ["C002", "C003"]})
        self.assertEqual(uit["aanvullen"], ["C001", "C003"])
        self.assertEqual(uit["dubbel"], 1)

    def test_geen_clips_niets_te_vergelijken(self) -> None:
        uit = canon_dubbele_kaarten([], [])
        self.assertEqual(uit["aanvullen"], [])
        self.assertIn("niets te vergelijken", uit["tekst"])


class Optie705Test(KaartTest):
    def test_bekend_model_geeft_menuprofiel(self) -> None:
        uit = canon_menuprofiel("EOS C70")
        self.assertTrue(uit["gevonden"])
        self.assertEqual(uit["profiel"]["basis_iso"], 800)

    def test_onbekend_model_meldt_dat(self) -> None:
        uit = canon_menuprofiel("EOS 5D")
        self.assertFalse(uit["gevonden"])
        self.assertIn("geen menuprofiel", uit["tekst"])


class Optie706Test(KaartTest):
    def test_canon_log_wordt_gemarkeerd(self) -> None:
        uit = canon_clog([{"naam": "A001", "gamma": "canon log 3"},
                          {"naam": "A002", "gamma": "standard"}])
        self.assertEqual(uit["aantal_log"], 1)
        self.assertEqual(uit["gewoon"], ["A002"])

    def test_zonder_gamma_onbekend(self) -> None:
        uit = canon_clog([{"naam": "A001"}])
        self.assertEqual(uit["onbekend"], ["A001"])
        self.assertEqual(uit["aantal_log"], 0)


class Optie707Test(KaartTest):
    def test_sporen_worden_per_scene_gekoppeld(self) -> None:
        uit = canon_audiosporen([{"track": "1", "scene": "S1"},
                                 {"track": "2", "scene": "S1"},
                                 {"track": "1", "scene": "S2"}])
        self.assertEqual(uit["aantal_scenes"], 2)
        self.assertEqual(len(uit["per_scene"]["S1"]), 2)

    def test_zonder_sporen_niets(self) -> None:
        uit = canon_audiosporen([])
        self.assertEqual(uit["aantal_sporen"], 0)


class Optie708Test(KaartTest):
    def test_belichting_wordt_bewaard(self) -> None:
        uit = canon_lichtmeting({"iso": 800, "aperture": 2.8, "shutterspeed": "1/50"})
        self.assertTrue(uit["gevonden"])
        self.assertEqual(uit["belichting"]["iso"], 800)

    def test_zonder_belichting_niets(self) -> None:
        uit = canon_lichtmeting({})
        self.assertFalse(uit["gevonden"])


class Optie709Test(KaartTest):
    def test_objectiefgegevens_worden_bewaard(self) -> None:
        uit = canon_objectiefgegevens({"lensmodel": "RF24-70mm", "focallength": 35})
        self.assertTrue(uit["gevonden"])
        self.assertEqual(uit["objectief"]["lensmodel"], "RF24-70mm")

    def test_zonder_objectief_niets(self) -> None:
        uit = canon_objectiefgegevens({})
        self.assertFalse(uit["gevonden"])


class Optie710Test(KaartTest):
    def test_firmware_wordt_genoteerd(self) -> None:
        uit = canon_firmware({"firmware": "1.0.5"})
        self.assertEqual(uit["firmware"], "1.0.5")

    def test_zonder_firmware_geen_versie(self) -> None:
        uit = canon_firmware({})
        self.assertIsNone(uit["firmware"])
        self.assertIn("niet vast te stellen", uit["tekst"])


class Optie711Test(KaartTest):
    def test_gevoeligheden_worden_gescheiden(self) -> None:
        uit = canon_dual_gain([{"naam": "A", "basis_iso": 800},
                               {"naam": "B", "basis_iso": 3200},
                               {"naam": "C"}])
        self.assertEqual(uit["aantal_groepen"], 2)
        self.assertEqual(uit["onbekend"], ["C"])

    def test_zonder_basis_iso_geen_groepen(self) -> None:
        uit = canon_dual_gain([{"naam": "A"}])
        self.assertEqual(uit["aantal_groepen"], 0)


class Optie712Test(KaartTest):
    def test_sensorformaat_uit_metadata(self) -> None:
        uit = canon_sensorformaat({"sensorformaat": "full frame"})
        self.assertTrue(uit["gelabeld"])
        self.assertIn("volledig beeld", uit["sensorformaat"])

    def test_sensorformaat_uit_model(self) -> None:
        uit = canon_sensorformaat(model="EOS R5 C")
        self.assertTrue(uit["gelabeld"])

    def test_onbekend_sensorformaat(self) -> None:
        uit = canon_sensorformaat({})
        self.assertFalse(uit["gelabeld"])


class Optie713Test(KaartTest):
    def test_body_s_worden_gescheiden(self) -> None:
        uit = canon_bodies([{"naam": "A", "model": "EOS C70"},
                            {"naam": "B", "model": "EOS C300 Mark III"},
                            {"naam": "C", "model": "EOS C70"}])
        self.assertEqual(uit["aantal_modellen"], 2)
        self.assertEqual(len(uit["per_model"]["EOS C70"]), 2)

    def test_zonder_model_onbekend(self) -> None:
        uit = canon_bodies([{"naam": "A"}])
        self.assertIn("onbekend", uit["per_model"])


class Optie714Test(KaartTest):
    def test_vertraging_wordt_herkend(self) -> None:
        uit = canon_vertraagd([{"naam": "A", "fps": 100},
                               {"naam": "B", "fps": 25}], project_fps=25)
        self.assertEqual(len(uit["vertraagd"]), 1)
        self.assertEqual(uit["vertraagd"][0]["factor"], 4.0)

    def test_zonder_fps_onbekend(self) -> None:
        uit = canon_vertraagd([{"naam": "A"}])
        self.assertEqual(uit["onbekend"], ["A"])


class Optie715Test(KaartTest):
    def test_ruisband_per_iso(self) -> None:
        self.assertEqual(canon_ruisbeoordeling(200)["band"], "gering")
        self.assertEqual(canon_ruisbeoordeling(12800)["band"], "sterk")

    def test_geen_getal_niets_te_beoordelen(self) -> None:
        uit = canon_ruisbeoordeling("auto")
        self.assertFalse(uit["beoordeeld"])


class Optie716Test(KaartTest):
    def test_beeldstijlen_worden_herkend(self) -> None:
        uit = canon_beeldstijlen([{"naam": "A", "beeldstijl": "cinema"},
                                  {"naam": "B", "beeldstijl": "standard"}])
        self.assertIn("cinema", uit["per_stijl"])
        self.assertIn("cinema", uit["uitleg"])

    def test_zonder_stijl_onbekend(self) -> None:
        uit = canon_beeldstijlen([{"naam": "A"}])
        self.assertEqual(uit["onbekend"], ["A"])


class Optie717Test(KaartTest):
    def test_update_wordt_gemeld(self) -> None:
        uit = canon_updates({"EOS C70": "1.0.5"}, {"EOS C70": "1.0.10"})
        self.assertEqual(len(uit["updates"]), 1)
        self.assertEqual(uit["updates"][0]["nieuwste"], "1.0.10")

    def test_zonder_beschikbare_versie_geen_melding(self) -> None:
        uit = canon_updates({"EOS C70": "1.0.5"}, {})
        self.assertEqual(uit["updates"], [])
        self.assertEqual(uit["onbekend"], ["EOS C70"])


class Optie718Test(KaartTest):
    def test_bekend_model_geeft_uitleesprofiel(self) -> None:
        uit = canon_uitleesprofiel("EOS C70")
        self.assertTrue(uit["gevonden"])
        self.assertIn("crm", uit["mappen"])

    def test_onbekend_model_veilig_profiel(self) -> None:
        uit = canon_uitleesprofiel("EOS 1DX")
        self.assertFalse(uit["gevonden"])
        self.assertTrue(uit["veilig"])
        self.assertIn("hele kaart mee", uit["tekst"])


class Optie719Test(KaartTest):
    def test_bestandslijst_voor_de_montage(self) -> None:
        self._bouw_kaart()
        uit = canon_naar_montage(self.map)
        self.assertIn("CRM/REEL_0001/A001C001_CANON.CRM", uit["mee"])
        self.assertIn("CONTENTS/CLIPS001/INDEX.MIF", uit["mee"])
        self.assertTrue(any("XML" in r.upper() or ".XML" in r for r in uit["mee"]))

    def test_lege_kaart_niets_voor_de_montage(self) -> None:
        uit = canon_naar_montage(self.leeg)
        self.assertEqual(uit["mee"], [])
        self.assertIn("Geen Canon-beeldbestanden", uit["tekst"])


class Optie720Test(KaartTest):
    def test_archiefprofiel_met_bewaartermijn(self) -> None:
        uit = canon_archief("RTL Serie A", "2026-12-17")
        self.assertEqual(uit["soort"], "ruw")
        self.assertEqual(uit["bewaartermijn_jaren"], 10)
        self.assertIn("RTL Serie A", uit["pad"])

    def test_onbekende_soort_wordt_geweigerd(self) -> None:
        with self.assertRaises(Canonfout):
            canon_archief("X", "2026-12-17", soort="tijdelijk")


def _tel_nog_na() -> int:
    """Hulpfunctie: het aantal punten in NOG_NA_TE_GAAN (voor de zekerheid getoetst)."""
    return len(NOG_NA_TE_GAAN)


class ConstantenTest(KaartTest):
    def test_nog_na_te_gaan_heeft_altijd_een_reden(self) -> None:
        self.assertGreaterEqual(_tel_nog_na(), 1)
        for punt in NOG_NA_TE_GAAN:
            self.assertTrue(punt["onderwerp"])
            self.assertTrue(punt["waarom"])

    def test_profielen_hebben_een_bron(self) -> None:
        for profiel in CANON_PROFIELEN:
            self.assertTrue(profiel["model"])
            self.assertTrue(profiel["bron"])


if __name__ == "__main__":
    unittest.main()
