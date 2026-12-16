"""Tests voor groep I (250-boek 138-154): media verwerken en preview."""
from __future__ import annotations

import hashlib
import tempfile
import unittest
from pathlib import Path

from inname import media_preview
def _maak_kaart() -> Path:
    """Een tijdelijke kaartmap met een paar nagebootste mediabestanden."""
    map_ = Path(tempfile.mkdtemp())
    return map_


class ProxiesTest(unittest.TestCase):
    """138 — proxies op specificatie."""

    def test_specificatie_schaalt_de_resolutie_met_behoud_van_verhouding(self) -> None:
        uit = media_preview.proxy_specificatie("dnxhr", breedte=4096, hoogte=2160, max_breedte=1920)
        self.assertEqual(uit["resolutie"], [1920, 1012])
        self.assertEqual(uit["codec"], "Avid DNxHR LB")

    def test_een_alias_voor_de_codec_wordt_herkend(self) -> None:
        uit = media_preview.proxy_specificatie("avc", max_breedte=1280)
        self.assertEqual(uit["codec"], "H.264 / AVC")
        self.assertEqual(uit["extensie"], ".mp4")

    def test_onbekende_codec_weigert(self) -> None:
        with self.assertRaises(media_preview.MediaFout):
            media_preview.proxy_specificatie("onzin-codec")

    def test_proxytaak_bouwt_de_lijst_en_schrijft_hem_weg(self) -> None:
        bron, doel = _maak_kaart(), _maak_kaart()
        (bron / "A001C001.mov").write_bytes(b"video")
        (bron / "A001C002.mov").write_bytes(b"video")
        (bron / "LEESMIJ.TXT").write_text("geen media", encoding="utf-8")
        uit = media_preview.proxytaak(bron, doel, klant="Werdens")
        self.assertEqual(uit["aantal"], 2)
        self.assertFalse(uit["uitgevoerd"])
        self.assertTrue((doel / "proxytaak.json").is_file())
        self.assertEqual(uit["geschreven"], str(doel / "proxytaak.json"))

    def test_proxytaak_weigert_een_map_die_niet_bestaat(self) -> None:
        with self.assertRaises(media_preview.MediaFout):
            media_preview.proxytaak(_maak_kaart() / "weg", _maak_kaart())


class TijdcodeOverlayTest(unittest.TestCase):
    """139 — tijdcode in het beeld (als plan)."""

    def test_overlay_noemt_clipnaam_en_tijdcode(self) -> None:
        uit = media_preview.tijdcode_overlay(
            [{"naam": "A001C001.mov", "tijdcode": "10:00:00:00"},
             {"naam": "A001C002.mov"}])
        self.assertEqual(uit["aantal"], 2)
        self.assertIn("A001C001.mov", uit["overlays"][0]["tekst"])
        self.assertIn("10:00:00:00", uit["overlays"][0]["tekst"])
        self.assertEqual(uit["zonder_tijdcode"], ["A001C002.mov"])
        self.assertFalse(uit["uitgevoerd"])

    def test_onbekende_positie_weigert(self) -> None:
        with self.assertRaises(media_preview.MediaFout):
            media_preview.tijdcode_overlay([], positie="ergens")


class AudioNormalisatieTest(unittest.TestCase):
    """140 — geluid op een vast niveau."""

    def test_berekent_de_aanpassing_waar_het_niveau_bekend_is(self) -> None:
        uit = media_preview.audio_normalisatie(
            [{"naam": "A.wav", "lufs": -18.0}, {"naam": "B.wav"}], doel_lufs=-23.0)
        self.assertEqual(uit["regels"][0]["winst_db"], -5.0)
        self.assertIsNone(uit["regels"][1]["winst_db"])
        self.assertEqual(uit["onbekend"], ["B.wav"])
        self.assertFalse(uit["uitgevoerd"])


class ContactsheetTest(unittest.TestCase):
    """141 — contactsheet per clip."""

    def test_plant_beeldjes_tussen_vijf_en_vijfennegentig_procent(self) -> None:
        uit = media_preview.contactsheet_plan("A001C001.mov", duur_seconden=60, aantal=6, kolommen=3)
        self.assertEqual(len(uit["beeldjes"]), 6)
        self.assertEqual(uit["beeldjes"][0]["deel"], 0.05)
        self.assertEqual(uit["beeldjes"][-1]["deel"], 0.95)
        self.assertEqual(uit["rijen"], 2)
        self.assertEqual(uit["beeldjes"][0]["tijdstip"], "00:00:03:00")

    def test_zonder_duur_weigert(self) -> None:
        with self.assertRaises(media_preview.MediaFout):
            media_preview.contactsheet_plan("A.mov", duur_seconden=0)

    def test_plan_wordt_in_de_werkmap_geschreven(self) -> None:
        werk = _maak_kaart()
        uit = media_preview.contactsheet_plan("A001C001.mov", duur_seconden=30, aantal=4, werkmap=werk)
        self.assertTrue((werk / "A001C001_contactsheet.json").is_file())
        self.assertEqual(uit["geschreven"], str(werk / "A001C001_contactsheet.json"))


class PosterframeTest(unittest.TestCase):
    """142 — posterframe kiezen."""

    def test_drie_kandidaten_met_het_midden_als_voorstel(self) -> None:
        uit = media_preview.posterframe_kandidaten("A001C001.mov", duur_seconden=100)
        self.assertEqual([k["deel"] for k in uit["kandidaten"]], [0.10, 0.50, 0.90])
        self.assertEqual(uit["voorstel"]["deel"], 0.50)
        self.assertIsNone(uit["gekozen"])

    def test_zonder_duur_weigert(self) -> None:
        with self.assertRaises(media_preview.MediaFout):
            media_preview.posterframe_kandidaten("A.mov", duur_seconden=0)


class KleurmetagegevensTest(unittest.TestCase):
    """143 — kleurmetagegevens."""

    def test_een_kleurbox_in_de_kop_wordt_gevonden(self) -> None:
        map_ = _maak_kaart()
        met = map_ / "met.mov"
        met.write_bytes(b"\x00\x00\x00\x18ftypqt  colrnclx\x00\x00")
        uit = media_preview.kleurmetagegevens([met])
        self.assertEqual(uit["regels"][0]["toestand"], "aanwezig")
        self.assertEqual(uit["zonder_kleurmetagegevens"], [])

    def test_zonder_kleurbox_wordt_gewaarschuwd(self) -> None:
        map_ = _maak_kaart()
        zonder = map_ / "zonder.mov"
        zonder.write_bytes(b"\x00\x00\x00\x18ftypqt  " + b"\x00" * 32)
        uit = media_preview.kleurmetagegevens([zonder])
        self.assertEqual(uit["regels"][0]["toestand"], "ontbreekt")
        self.assertIn("zonder.mov", uit["zonder_kleurmetagegevens"])


class HdrTest(unittest.TestCase):
    """144 — HDR-detectie."""

    def test_hdr_signaal_scheidt_het_materiaal(self) -> None:
        map_ = _maak_kaart()
        hdr = map_ / "hdr.mov"
        hdr.write_bytes(b"\x00\x00\x00\x18ftyp" + b"smpte2084" + b"\x00" * 16)
        sdr = map_ / "sdr.mov"
        sdr.write_bytes(b"\x00\x00\x00\x18ftyp" + b"\x00" * 32)
        uit = media_preview.hdr_scheiding([hdr, sdr])
        self.assertIn("hdr.mov", uit["hdr"])
        self.assertIn("sdr.mov", uit["sdr"])

    def test_onleesbare_clip_gaat_naar_onbekend(self) -> None:
        uit = media_preview.hdr_scheiding([str(_maak_kaart() / "bestaat-niet.mov")])
        self.assertEqual(len(uit["onbekend"]), 1)


class FramerateTest(unittest.TestCase):
    """145 — framerate-controle."""

    def test_de_afwijkende_beeldsnelheid_wordt_gemeld(self) -> None:
        uit = media_preview.framerate_controle(
            [{"naam": "A.mov", "fps": 25}, {"naam": "B.mov", "fps": 25}, {"naam": "C.mov", "fps": 50}])
        self.assertEqual(uit["norm"], 25)
        self.assertEqual([a["clip"] for a in uit["afwijkend"]], ["C.mov"])

    def test_zonder_beeldsnelheid_verzint_niets(self) -> None:
        uit = media_preview.framerate_controle([{"naam": "A.mov"}])
        self.assertIsNone(uit["norm"])
        self.assertIn("niets te vergelijken", uit["tekst"])


class ResolutieMixTest(unittest.TestCase):
    """146 — resolutiemix."""

    def test_gemengde_resoluties_worden_gesignaleerd(self) -> None:
        uit = media_preview.resolutie_mix(
            [{"naam": "A.mov", "breedte": 1920, "hoogte": 1080},
             {"naam": "B.mov", "breedte": 4096, "hoogte": 2160}])
        self.assertTrue(uit["gemengd"])
        self.assertEqual(set(uit["groepen"]), {"1920x1080", "4096x2160"})

    def test_een_enkele_resolutie_is_niet_gemengd(self) -> None:
        uit = media_preview.resolutie_mix([{"naam": "A.mov", "breedte": 1920, "hoogte": 1080}])
        self.assertFalse(uit["gemengd"])


class LengteControleTest(unittest.TestCase):
    """147 — lengtecontrole."""

    def test_korte_en_lange_clips_worden_gemarkeerd(self) -> None:
        uit = media_preview.lengte_controle(
            [{"naam": "kort.mov", "duur": 0.5}, {"naam": "goed.mov", "duur": 60},
             {"naam": "lang.mov", "duur": 4000}], min_seconden=1.0, max_seconden=3600.0)
        self.assertEqual([c["clip"] for c in uit["te_kort"]], ["kort.mov"])
        self.assertEqual([c["clip"] for c in uit["te_lang"]], ["lang.mov"])

    def test_onmogelijke_grenzen_weigeren(self) -> None:
        with self.assertRaises(media_preview.MediaFout):
            media_preview.lengte_controle([], min_seconden=10, max_seconden=5)


class GeluidKoppelenTest(unittest.TestCase):
    """148 — geluid koppelen."""

    def test_audio_wordt_op_naam_aan_de_clip_gekoppeld(self) -> None:
        uit = media_preview.geluid_koppelen(
            [{"naam": "A001C001.mov"}], ["/kaart/A001C001.WAV", "/kaart/losse-take.wav"])
        self.assertEqual(uit["koppelingen"][0]["clip"], "A001C001.mov")
        self.assertEqual(uit["niet_gekoppeld"], ["losse-take.wav"])


class TranscriptieTest(unittest.TestCase):
    """149 — transcriptie (taaklijst)."""

    def test_taaklijst_wijst_per_clip_een_tekstbestand_aan(self) -> None:
        doel = _maak_kaart()
        uit = media_preview.transcriptie_taken([{"naam": "A001C001.mov"}], doel)
        self.assertEqual(uit["aantal"], 1)
        self.assertFalse(uit["uitgevoerd"])
        self.assertTrue(uit["taken"][0]["uit"].endswith("A001C001.txt"))

    def test_ontbrekende_doelmap_weigert(self) -> None:
        with self.assertRaises(media_preview.MediaFout):
            media_preview.transcriptie_taken([{"naam": "A.mov"}], _maak_kaart() / "weg")


class ReviewversiesTest(unittest.TestCase):
    """150 — reviewversies."""

    def test_plant_lichte_bestanden_en_schrijft_de_taak(self) -> None:
        doel = _maak_kaart()
        uit = media_preview.reviewversies([{"naam": "A001C001.mov"}], doel)
        self.assertEqual(uit["specificatie"]["codec"], "H.264 / AVC")
        self.assertEqual(uit["aantal"], 1)
        self.assertTrue((doel / "reviewversie.json").is_file())


class WatermerkTest(unittest.TestCase):
    """151 — watermerk op previews."""

    def test_specificatie_met_tekst_en_dekking(self) -> None:
        uit = media_preview.watermerk_specificatie("WERDENS MEDIA", dekking=0.4)
        self.assertEqual(uit["dekking"], 0.4)
        self.assertFalse(uit["uitgevoerd"])

    def test_onmogelijke_dekking_weigert(self) -> None:
        with self.assertRaises(media_preview.MediaFout):
            media_preview.watermerk_specificatie("x", dekking=2.0)
        with self.assertRaises(media_preview.MediaFout):
            media_preview.watermerk_specificatie("   ")


class InventarisatieTest(unittest.TestCase):
    """152 — inventarisatie."""

    def test_loopt_de_kaart_door_en_telt_grootte(self) -> None:
        bron = _maak_kaart()
        (bron / "A001C001.mov").write_bytes(b"x" * 100)
        (bron / "A001C002.mov").write_bytes(b"x" * 50)
        (bron / "notities.txt").write_text("geen media", encoding="utf-8")
        uit = media_preview.inventarisatie(bron)
        self.assertEqual(uit["aantal"], 2)
        self.assertEqual(uit["totaal_bytes"], 150)
        self.assertEqual(uit["per_extensie"][".mov"]["aantal"], 2)

    def test_hash_is_de_echte_sha256(self) -> None:
        bron = _maak_kaart()
        (bron / "A001C001.mov").write_bytes(b"abc")
        uit = media_preview.inventarisatie(bron, met_hash=True)
        verwacht = hashlib.sha256(b"abc").hexdigest()
        self.assertEqual(uit["clips"][0]["sha256"], verwacht)

    def test_ontbrekende_map_weigert(self) -> None:
        with self.assertRaises(media_preview.MediaFout):
            media_preview.inventarisatie(_maak_kaart() / "weg")


class SlimmeThumbnailsTest(unittest.TestCase):
    """153 — thumbnails per scène."""

    def test_een_tegel_per_scene(self) -> None:
        uit = media_preview.slimme_thumbnails([
            {"naam": "A.mov", "scène": "1A"}, {"naam": "B.mov", "scène": "1A"},
            {"naam": "C.mov", "scène": "2B"}])
        self.assertEqual(uit["aantal_tegels"], 2)
        self.assertEqual(uit["scènes"][0]["aantal_clips"], 2)
        self.assertEqual(uit["scènes"][0]["representant"], "A.mov")

    def test_clip_zonder_scene_blijft_apart(self) -> None:
        uit = media_preview.slimme_thumbnails([{"naam": "A.mov"}])
        self.assertEqual(uit["zonder_scene"], ["A.mov"])


class FormaatOmzettenTest(unittest.TestCase):
    """154 — formaat omzetten (plan met de echte bron)."""

    def test_herkent_de_bron_uit_de_bestandskop(self) -> None:
        map_ = _maak_kaart()
        wav = map_ / "A001C001.wav"
        wav.write_bytes(b"RIFF" + b"\x00" * 40)
        uit = media_preview.formaat_omzetten(wav, "mov")
        self.assertIn("WAV", uit["bron_formaat"])
        self.assertFalse(uit["uitgevoerd"])
        self.assertEqual(uit["doel_bestand"], "A001C001.mov")

    def test_onbekende_bron_weigert(self) -> None:
        map_ = _maak_kaart()
        onbekend = map_ / "raar.bin"
        onbekend.write_bytes(b"\x01\x02\x03\x04")
        with self.assertRaises(media_preview.MediaFout):
            media_preview.formaat_omzetten(onbekend, "mov")

    def test_ontbrekend_bestand_weigert(self) -> None:
        with self.assertRaises(media_preview.MediaFout):
            media_preview.formaat_omzetten(_maak_kaart() / "weg.mov", "mov")


class BeschrijfTest(unittest.TestCase):
    def test_beschrijf_toont_alle_functienamen(self) -> None:
        tekst = media_preview.beschrijf()
        for _, _, functie in media_preview.OPTIES:
            self.assertIn(functie, tekst)
        self.assertEqual(len(media_preview.OPTIES), 17)

    def test_elke_functie_bestaat_echt(self) -> None:
        for nummer, titel, functie in media_preview.OPTIES:
            self.assertTrue(callable(getattr(media_preview, functie, None)),
                            f"Optie {nummer} ({titel}) mist functie {functie}")


if __name__ == "__main__":
    unittest.main()
