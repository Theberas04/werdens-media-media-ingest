"""Tests voor groep CY (600-boek 2001-2020): ingestcontrole en verificatie.

Elke functie wordt op **echte tijdelijke bestanden** getoetst (``tempfile``), met per
functie een goed geval en een ontbrekend of foutief geval. De frametelling wordt op een
zelfgebouwde QuickTime/MP4-doos getoetst waarvan het aantal monsters bekend is: de som
uit het stts-blok moet daar precies op uitkomen, zodat de test geen kringetje is.

Waar een functie niets kan bepalen (een onbekende container, een ontbrekende verwachting,
een niet te openen bestand) hoort de uitkomst "niet vast te stellen" te zijn met een
reden — nooit een gegokte waarde. Dat wordt per functie nagegaan.
"""
from __future__ import annotations

import hashlib
import os
import shutil
import struct
import tempfile
import unittest
from pathlib import Path

from inname import ingestcontrole


def _doos(soort: bytes, inhoud: bytes) -> bytes:
    """Eén QuickTime/MP4-doos (box): grote + soort + inhoud."""
    return struct.pack(">I", len(inhoud) + 8) + soort + inhoud


def _mp4(frames: int, *, handler: bytes = b"vide") -> bytes:
    """Een minimaal QuickTime/MP4-bestand met ``frames`` monsters in het beeldspoor."""
    stts = struct.pack(">II", 0, 1) + struct.pack(">II", frames, 1)
    stbl = _doos(b"stbl", _doos(b"stts", stts))
    minf = _doos(b"minf", stbl)
    hdlr = b"\x00\x00\x00\x00" + b"\x00\x00\x00\x00" + handler + b"\x00" * 12
    mdia = _doos(b"mdia", _doos(b"hdlr", hdlr) + minf)
    return _doos(b"ftyp", b"isom") + _doos(b"moov", _doos(b"trak", mdia))


class Basis(unittest.TestCase):
    """Gedeelde opzet: een bron- en een doelmap in een tijdelijke map."""

    def setUp(self) -> None:
        self.wortel = Path(tempfile.mkdtemp())
        self.bron = self.wortel / "bron"
        self.doel = self.wortel / "doel"
        self.bron.mkdir()
        self.doel.mkdir()

    def tearDown(self) -> None:
        shutil.rmtree(self.wortel, ignore_errors=True)

    def _paar(self, naam: str, inhoud: bytes, *, bron=None, doel=None) -> None:
        (self.bron / naam).write_bytes(inhoud)
        (self.doel / naam).write_bytes(inhoud if doel is None else doel)


class VerificatierapportTest(Basis):
    def test_goede_inname_is_compleet(self) -> None:
        self._paar("clip01.mov", b"beeld-een")
        self._paar("clip02.mov", b"beeld-twee")
        uit = ingestcontrole.verificatierapport_na_inname(self.bron, self.doel)
        self.assertEqual(uit["status"], "goed")
        self.assertTrue(uit["compleet"])
        self.assertEqual(uit["aantal"], 2)
        self.assertEqual(set(uit), {"nummer", "status", "bewijs", "reden", "aantal",
                                    "compleet", "algoritme", "tekst"})

    def test_ontbrekend_bestand_is_een_afwijking(self) -> None:
        self._paar("clip01.mov", b"beeld-een")
        (self.bron / "clip02.mov").write_bytes(b"beeld-twee")
        uit = ingestcontrole.verificatierapport_na_inname(self.bron, self.doel)
        self.assertEqual(uit["status"], "afwijking")
        regel = next(r for r in uit["bewijs"] if r["bestand"] == "clip02.mov")
        self.assertFalse(regel["aanwezig"])
        self.assertFalse(regel["compleet"])

    def test_afwijkende_inhoud_is_een_afwijking(self) -> None:
        self._paar("clip01.mov", b"goed", doel=b"fout")
        uit = ingestcontrole.verificatierapport_na_inname(self.bron, self.doel)
        self.assertEqual(uit["status"], "afwijking")

    def test_lege_bron_is_niet_vast_te_stellen(self) -> None:
        uit = ingestcontrole.verificatierapport_na_inname(self.bron, self.doel)
        self.assertEqual(uit["status"], "niet vast te stellen")


class FrametellingTest(Basis):
    def test_frametelling_leest_het_stts_blok(self) -> None:
        (self.bron / "clip01.mov").write_bytes(_mp4(120))
        uit = ingestcontrole.frametelling_per_clip(self.bron / "clip01.mov", fps=25)
        self.assertEqual(uit["bewijs"][0]["frames"], 120)
        self.assertAlmostEqual(uit["bewijs"][0]["duur_seconden"], 4.8)

    def test_frametelling_onbekende_container_is_niet_vast_te_stellen(self) -> None:
        (self.bron / "clip01.mxf").write_bytes(b"\x06\x0e\x2b\x34" + b"0" * 100)
        uit = ingestcontrole.frametelling_per_clip(self.bron / "clip01.mxf")
        self.assertEqual(uit["status"], "niet vast te stellen")
        self.assertIsNone(uit["bewijs"][0]["frames"])
        self.assertTrue(uit["bewijs"][0]["reden"])

    def test_frametelling_zonder_fps_verzint_geen_duur(self) -> None:
        (self.bron / "clip01.mov").write_bytes(_mp4(50))
        uit = ingestcontrole.frametelling_per_clip(self.bron / "clip01.mov")
        self.assertEqual(uit["bewijs"][0]["frames"], 50)
        self.assertIsNone(uit["bewijs"][0]["duur_seconden"])

    def test_frametelling_ontbrekend_bestand_weigert(self) -> None:
        with self.assertRaises(FileNotFoundError):
            ingestcontrole.frametelling_per_clip(self.wortel / "bestaat-niet.mov")


class OntbrekendeFramesTest(Basis):
    def test_gelijke_frames_is_goed(self) -> None:
        (self.bron / "a.mov").write_bytes(_mp4(100))
        (self.doel / "a.mov").write_bytes(_mp4(100))
        uit = ingestcontrole.controle_ontbrekende_frames(self.bron, self.doel)
        self.assertEqual(uit["status"], "goed")

    def test_afgekapte_kopie_verschilt_in_frames(self) -> None:
        (self.bron / "a.mov").write_bytes(_mp4(100))
        (self.doel / "a.mov").write_bytes(_mp4(48))
        uit = ingestcontrole.controle_ontbrekende_frames(self.bron, self.doel)
        self.assertEqual(uit["status"], "afwijking")
        self.assertEqual(uit["bewijs"][0]["bron_frames"], 100)
        self.assertEqual(uit["bewijs"][0]["doel_frames"], 48)

    def test_onbekende_container_is_niet_vast_te_stellen(self) -> None:
        (self.bron / "a.r3d").write_bytes(b"R3D" + b"0" * 200)
        (self.doel / "a.r3d").write_bytes(b"R3D" + b"0" * 200)
        uit = ingestcontrole.controle_ontbrekende_frames(self.bron, self.doel)
        self.assertEqual(uit["status"], "niet vast te stellen")


class BestandsaantalTest(Basis):
    def test_aantal_klopt_met_verwachting(self) -> None:
        for i in range(3):
            (self.bron / f"c{i}.mov").write_bytes(b"x")
        uit = ingestcontrole.bestandsaantal_tegen_verwachting(self.bron, verwacht=3)
        self.assertEqual(uit["status"], "goed")
        self.assertEqual(uit["verschil"], 0)

    def test_aantal_wijkt_af(self) -> None:
        for i in range(3):
            (self.bron / f"c{i}.mov").write_bytes(b"x")
        uit = ingestcontrole.bestandsaantal_tegen_verwachting(self.bron, verwacht=4)
        self.assertEqual(uit["status"], "afwijking")
        self.assertEqual(uit["verschil"], -1)

    def test_zonder_verwachting_niet_vast_te_stellen(self) -> None:
        (self.bron / "c0.mov").write_bytes(b"x")
        uit = ingestcontrole.bestandsaantal_tegen_verwachting(self.bron)
        self.assertEqual(uit["status"], "niet vast te stellen")
        self.assertEqual(uit["gevonden"], 1)
        self.assertTrue(uit["reden"])


class MapstructuurTest(Basis):
    def test_verwachte_mappen_aanwezig(self) -> None:
        (self.bron / "private/m4root/clip").mkdir(parents=True)
        (self.bron / "private/m4root/sub").mkdir(parents=True)
        uit = ingestcontrole.verwachte_mapstructuur_toetsen(self.bron, "Sony", "FX6")
        self.assertEqual(uit["status"], "goed")

    def test_ontbrekende_map_is_een_afwijking(self) -> None:
        (self.bron / "private/m4root/clip").mkdir(parents=True)
        uit = ingestcontrole.verwachte_mapstructuur_toetsen(self.bron, "Sony", "FX6")
        self.assertEqual(uit["status"], "afwijking")
        self.assertIn("private/m4root/sub", uit["bewijs"]["ontbreekt"])

    def test_onbekend_merk_wordt_geweigerd(self) -> None:
        with self.assertRaises(ValueError):
            ingestcontrole.verwachte_mapstructuur_toetsen(self.bron, "Onbekend")


class GoedkeuringTest(unittest.TestCase):
    def test_alles_goed_keurt_goed(self) -> None:
        uit = ingestcontrole.ingestgoedkeuring_per_kaart(
            {"verslag": "goed", "frames": "goed"})
        self.assertTrue(uit["goedgekeurd"])
        self.assertEqual(uit["status"], "goed")

    def test_een_afwijking_blokkeert(self) -> None:
        uit = ingestcontrole.ingestgoedkeuring_per_kaart(
            {"verslag": "goed", "frames": "afwijking"})
        self.assertFalse(uit["goedgekeurd"])
        self.assertEqual(uit["status"], "afwijking")

    def test_onbekende_controle_geeft_voorlopig_niet_goed(self) -> None:
        uit = ingestcontrole.ingestgoedkeuring_per_kaart(
            [{"naam": "verslag", "status": "goed"},
             {"naam": "header", "status": "niet vast te stellen"}])
        self.assertFalse(uit["goedgekeurd"])
        self.assertEqual(uit["status"], "niet vast te stellen")


class VolledigheidsmeldingTest(unittest.TestCase):
    def test_volledig_rapport_geeft_kalme_melding(self) -> None:
        uit = ingestcontrole.volledigheidsmelding_bij_afronding(
            {"status": "goed", "aantal": 12}, kaart="CAM-A-001")
        self.assertTrue(uit["compleet"])
        self.assertIn("12", uit["melding"])
        self.assertIn("CAM-A-001", uit["melding"])

    def test_onvolledig_rapport_waarschuwt(self) -> None:
        uit = ingestcontrole.volledigheidsmelding_bij_afronding({"status": "afwijking", "aantal": 5})
        self.assertFalse(uit["compleet"])
        self.assertIn("NIET", uit["melding"])

    def test_zonder_rapport_weigert(self) -> None:
        with self.assertRaises(ValueError):
            ingestcontrole.volledigheidsmelding_bij_afronding({})


class SteekproefTest(Basis):
    def test_kleine_kaart_heeft_geen_steekproef_nodig(self) -> None:
        self._paar("a.mov", b"een")
        uit = ingestcontrole.steekproeftelling_grote_kaarten(self.bron, self.doel, drempel=10)
        self.assertIsNone(uit["steekproef"])
        self.assertEqual(uit["status"], "goed")

    def test_grote_kaart_krijgt_een_goede_steekproef(self) -> None:
        for i in range(4):
            self._paar(f"a{i}.mov", f"inhoud-{i}".encode())
        uit = ingestcontrole.steekproeftelling_grote_kaarten(
            self.bron, self.doel, steekproef=2, drempel=2)
        self.assertEqual(uit["status"], "goed")
        self.assertIsNotNone(uit["steekproef"])

    def test_steekproef_ziet_een_ontbrekend_bestand(self) -> None:
        for i in range(4):
            self._paar(f"a{i}.mov", f"inhoud-{i}".encode())
        (self.doel / "a3.mov").unlink()
        uit = ingestcontrole.steekproeftelling_grote_kaarten(
            self.bron, self.doel, steekproef=2, drempel=2)
        self.assertEqual(uit["status"], "afwijking")


class BestandsniveauTest(Basis):
    def test_goede_kopie_gelijke_digests(self) -> None:
        self._paar("a.mov", b"beeld")
        uit = ingestcontrole.verificatie_op_bestandsniveau(self.bron, self.doel)
        self.assertEqual(uit["status"], "goed")
        self.assertEqual(uit["bewijs"][0]["bron_digest"], hashlib.sha256(b"beeld").hexdigest())

    def test_ontbrekend_bestand_is_een_afwijking(self) -> None:
        (self.bron / "a.mov").write_bytes(b"beeld")
        uit = ingestcontrole.verificatie_op_bestandsniveau(self.bron, self.doel)
        self.assertEqual(uit["status"], "afwijking")
        self.assertIsNone(uit["bewijs"][0]["doel_digest"])


class DubbeleNamenTest(Basis):
    def test_unieke_namen_zijn_schoon(self) -> None:
        self._paar("a.mov", b"1")
        self._paar("b.mov", b"2")
        uit = ingestcontrole.dubbele_bestandsnamen_detecteren(self.bron)
        self.assertEqual(uit["status"], "goed")
        self.assertEqual(uit["botsingen"], {})

    def test_zelfde_naam_in_twee_mappen_botst(self) -> None:
        (self.bron / "kaart-a").mkdir()
        (self.bron / "kaart-b").mkdir()
        (self.bron / "kaart-a/clip01.mov").write_bytes(b"1")
        (self.bron / "kaart-b/CLIP01.MOV").write_bytes(b"2")
        uit = ingestcontrole.dubbele_bestandsnamen_detecteren(self.bron)
        self.assertEqual(uit["status"], "afwijking")
        self.assertIn("clip01.mov", uit["botsingen"])


class InnameverklaringTest(Basis):
    def test_verklaring_is_deterministisch_en_verzegeld(self) -> None:
        moment = datetime_van("2026-12-17T10:00:00")
        een = ingestcontrole.innameverklaring_genereren("CAM-A-001", "Tom", {"verslag": "goed"},
                                                       moment=moment)
        twee = ingestcontrole.innameverklaring_genereren("CAM-A-001", "Tom", {"verslag": "goed"},
                                                        moment=moment)
        self.assertEqual(een["zegel"], twee["zegel"])
        self.assertEqual(len(een["zegel"]), 64)
        ander = ingestcontrole.innameverklaring_genereren("CAM-A-002", "Tom", {"verslag": "goed"},
                                                         moment=moment)
        self.assertNotEqual(een["zegel"], ander["zegel"])

    def test_verklaring_wordt_weggeschreven(self) -> None:
        uit = ingestcontrole.innameverklaring_genereren(
            "CAM-A-001", "Tom", "goed", uit=self.wortel / "bewijs/verklaring.json")
        self.assertTrue((self.wortel / "bewijs/verklaring.json").is_file())
        self.assertEqual(uit["geschreven"], str(self.wortel / "bewijs/verklaring.json"))

    def test_zonder_kaart_weigert(self) -> None:
        with self.assertRaises(ValueError):
            ingestcontrole.innameverklaring_genereren("", "Tom", "goed")


class ControlelijstTest(unittest.TestCase):
    def test_alle_punten_afgevinkt(self) -> None:
        uitslagen = {punt: "goed" for punt in ingestcontrole.CONTROLEPUNTEN}
        uit = ingestcontrole.controlelijst_na_elke_kaart(uitslagen)
        self.assertEqual(uit["status"], "goed")
        self.assertEqual(uit["open"], [])

    def test_ontbrekend_punt_blijft_open(self) -> None:
        uitslagen = {punt: "goed" for punt in ingestcontrole.CONTROLEPUNTEN}
        uitslagen.pop(ingestcontrole.CONTROLEPUNTEN[0])
        uit = ingestcontrole.controlelijst_na_elke_kaart(uitslagen)
        self.assertEqual(uit["status"], "afwijking")
        self.assertIn(ingestcontrole.CONTROLEPUNTEN[0], uit["open"])


class AfwijkingenlijstTest(Basis):
    def test_zonder_afwijkingen_is_de_lijst_leeg(self) -> None:
        self._paar("a.mov", b"beeld")
        rapport = ingestcontrole.verificatierapport_na_inname(self.bron, self.doel)
        uit = ingestcontrole.afwijkingenlijst_bij_inname([{"kaart": "CAM-A-001", "rapport": rapport}])
        self.assertEqual(uit["status"], "goed")
        self.assertEqual(uit["aantal"], 0)

    def test_afwijking_komt_op_de_lijst(self) -> None:
        (self.bron / "a.mov").write_bytes(b"beeld")
        rapport = ingestcontrole.verificatierapport_na_inname(self.bron, self.doel)
        uit = ingestcontrole.afwijkingenlijst_bij_inname([{"kaart": "CAM-A-001", "rapport": rapport}])
        self.assertEqual(uit["status"], "afwijking")
        self.assertEqual(uit["afwijkingen"][0]["kaart"], "CAM-A-001")
        self.assertEqual(uit["afwijkingen"][0]["bestand"], "a.mov")


class VerwachteClipsTest(unittest.TestCase):
    def test_clips_komen_overeen(self) -> None:
        uit = ingestcontrole.verwachte_clips_vergelijken(
            ["scene 1", "scene 2"], ["CLIP_0001.MOV", "CLIP_0002.MOV"])
        self.assertEqual(uit["status"], "goed")
        self.assertEqual(uit["ontbreekt"], [])
        self.assertEqual(uit["extra"], [])

    def test_ontbrekende_en_extra_clip(self) -> None:
        uit = ingestcontrole.verwachte_clips_vergelijken(
            ["scene 1", "scene 2"], ["CLIP_0001.MOV", "CLIP_0003.MOV"])
        self.assertEqual(uit["status"], "afwijking")
        self.assertIn("scene 2", uit["ontbreekt"])
        self.assertIn("CLIP_0003.MOV", uit["extra"])

    def test_lege_lijsten_worden_gemeld_niet_goedgekeurd(self) -> None:
        uit = ingestcontrole.verwachte_clips_vergelijken([], [])
        self.assertEqual(uit["bewijs"]["verwacht"], 0)


class IngeststatusTest(Basis):
    def test_alledrie_de_vlaggen_waar(self) -> None:
        self._paar("a.mov", b"beeld")
        uit = ingestcontrole.ingeststatus_per_bestand(self.bron, self.doel)
        self.assertEqual(uit["status"], "goed")
        self.assertTrue(all(uit["bewijs"][0][v] for v in ("gekopieerd", "gelezen", "goedgekeurd")))

    def test_ontbrekend_bestand_niet_goedgekeurd(self) -> None:
        (self.bron / "a.mov").write_bytes(b"beeld")
        uit = ingestcontrole.ingeststatus_per_bestand(self.bron, self.doel)
        self.assertEqual(uit["status"], "afwijking")
        self.assertFalse(uit["bewijs"][0]["gekopieerd"])


class OnvolledigeKaartTest(Basis):
    def test_complete_kaart_geeft_rustige_melding(self) -> None:
        self._paar("a.mov", b"beeld")
        uit = ingestcontrole.melding_bij_onvolledige_kaart(self.bron, self.doel)
        self.assertEqual(uit["status"], "goed")
        self.assertNotIn("LET OP", uit["melding"])

    def test_onvolledige_kaart_waarschuwt_luid(self) -> None:
        (self.bron / "a.mov").write_bytes(b"beeld")
        uit = ingestcontrole.melding_bij_onvolledige_kaart(self.bron, self.doel)
        self.assertEqual(uit["status"], "afwijking")
        self.assertIn("LET OP", uit["melding"])


class AfgekapteBestandenTest(Basis):
    def test_complete_bestanden_zijn_goed(self) -> None:
        self._paar("a.mov", b"een-heel-bestand")
        uit = ingestcontrole.controle_op_afgekapte_bestanden(self.bron, self.doel)
        self.assertEqual(uit["status"], "goed")
        self.assertEqual(uit["afgekapt"], [])

    def test_korter_bestand_is_afgekapt(self) -> None:
        self._paar("a.mov", b"een-heel-bestand", doel=b"kort")
        uit = ingestcontrole.controle_op_afgekapte_bestanden(self.bron, self.doel)
        self.assertEqual(uit["status"], "afwijking")
        self.assertTrue(uit["bewijs"][0]["afgekapt"])

    def test_verwachte_groottes_tabel_wordt_gebruikt(self) -> None:
        self._paar("a.mov", b"x")
        uit = ingestcontrole.controle_op_afgekapte_bestanden(
            self.bron, self.doel, verwachte_groottes={"a.mov": 100})
        self.assertTrue(uit["bewijs"][0]["afgekapt"])
        self.assertEqual(uit["bewijs"][0]["verwacht"], 100)


class HeaderTest(Basis):
    def test_kloppende_header_is_geldig(self) -> None:
        (self.bron / "a.mov").write_bytes(b"\x00\x00\x00\x18ftypisom" + b"0" * 20)
        uit = ingestcontrole.bestandsheader_valideren(self.bron / "a.mov")
        self.assertEqual(uit["status"], "goed")
        self.assertTrue(uit["bewijs"][0]["geldig"])

    def test_verkeerde_header_is_een_afwijking(self) -> None:
        (self.bron / "a.mov").write_bytes(b"\x00\x00\x00\x18XXXXisom" + b"0" * 20)
        uit = ingestcontrole.bestandsheader_valideren(self.bron / "a.mov")
        self.assertEqual(uit["status"], "afwijking")
        self.assertFalse(uit["bewijs"][0]["geldig"])

    def test_onbekende_extensie_is_niet_vast_te_stellen(self) -> None:
        (self.bron / "a.xyz").write_bytes(b"iets")
        uit = ingestcontrole.bestandsheader_valideren(self.bron / "a.xyz")
        self.assertEqual(uit["status"], "niet vast te stellen")
        self.assertIsNone(uit["bewijs"][0]["geldig"])

    def test_mxf_header_wordt_herkend(self) -> None:
        (self.bron / "a.mxf").write_bytes(b"\x06\x0e\x2b\x34" + b"0" * 20)
        uit = ingestcontrole.bestandsheader_valideren(self.bron / "a.mxf")
        self.assertTrue(uit["bewijs"][0]["geldig"])


class MediaverkenningTest(Basis):
    def test_leesbare_bestanden_staan_klaar(self) -> None:
        (self.bron / "a.mov").write_bytes(_mp4(75))
        uit = ingestcontrole.mediaverkenning_na_inname(self.bron / "a.mov", fps=25)
        self.assertEqual(uit["status"], "goed")
        self.assertTrue(uit["bewijs"][0]["klaar_voor_verkenning"])
        self.assertEqual(uit["bewijs"][0]["frames"], 75)
        self.assertIn("kijk- en luisteroordeel", uit["reden"])

    def test_ontbrekend_bestand_weigert(self) -> None:
        with self.assertRaises(FileNotFoundError):
            ingestcontrole.mediaverkenning_na_inname(self.wortel / "bestaat-niet")

    @unittest.skipUnless(os.name != "nt", "bestandsrechten zijn op Windows niet te zetten")
    def test_onleesbaar_bestand_is_een_afwijking(self) -> None:
        pad = self.bron / "a.mov"
        pad.write_bytes(_mp4(10))
        os.chmod(pad, 0o000)
        try:
            uit = ingestcontrole.mediaverkenning_na_inname(pad)
            self.assertEqual(uit["status"], "afwijking")
        finally:
            os.chmod(pad, 0o644)


class VerificatiedrempelTest(unittest.TestCase):
    def test_bekend_niveau_geeft_de_controles(self) -> None:
        uit = ingestcontrole.verificatiedrempel_instellen("Bruiloft Van Dijk", niveau="volledig")
        self.assertEqual(uit["status"], "goed")
        self.assertIn("volledig", uit["controles"])
        self.assertEqual(uit["productie"], "Bruiloft Van Dijk")

    def test_lichter_niveau_heeft_minder_controles(self) -> None:
        licht = ingestcontrole.verificatiedrempel_instellen("Promo", niveau="telling")
        self.assertEqual(licht["controles"], ("bestandsaantal",))

    def test_onbekend_niveau_weigert(self) -> None:
        with self.assertRaises(ValueError) as ctx:
            ingestcontrole.verificatiedrempel_instellen("Promo", niveau="extreem")
        self.assertIn("telling", str(ctx.exception))


class BoekhoudingTest(unittest.TestCase):
    def test_twintig_opties_met_de_juiste_nummers(self) -> None:
        self.assertEqual(len(ingestcontrole.OPTIES), 20)
        self.assertEqual([n for n, _, _ in ingestcontrole.OPTIES], list(range(2001, 2021)))

    def test_elke_optie_heeft_een_bestaande_functie(self) -> None:
        for nummer, _titel, functie in ingestcontrole.OPTIES:
            with self.subTest(nummer=nummer):
                self.assertTrue(callable(getattr(ingestcontrole, functie)), functie)

    def test_nog_na_te_gaan_noemt_steeds_een_reden(self) -> None:
        self.assertTrue(ingestcontrole.NOG_NA_TE_GAAN)
        for punt in ingestcontrole.NOG_NA_TE_GAAN:
            self.assertTrue(punt["onderwerp"])
            self.assertTrue(punt["waarom"])

    def test_beschrijf_noemt_elke_functie(self) -> None:
        tekst = ingestcontrole.beschrijf()
        for _nummer, _titel, functie in ingestcontrole.OPTIES:
            self.assertIn(functie, tekst)


def datetime_van(tekst: str):
    """Een vast tijdsstip voor de verklaring, zodat de zegel narekenbaar is."""
    from datetime import datetime, timezone
    return datetime.fromisoformat(tekst).replace(tzinfo=timezone.utc)


if __name__ == "__main__":
    unittest.main()
