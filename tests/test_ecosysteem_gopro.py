"""Tests voor het GoPro- en actiecamera-ecosysteem (500-boek 761-780).

Er wordt met een nagebouwde kaartmap in een tijdelijk mapje gewerkt: nepgemaakte
MP4-bestanden met echte dozen (``ftyp``, ``moov`` met ``mvhd``/``trak``/``stsd``/
``stts``/``colr``) en een GPMF-spoor. Zo wordt bewezen dat elke functie echt in de
bestandsnaam, de dozen en het GPMF-spoor kijkt en niets gokt.
"""
from __future__ import annotations

import json
import tempfile
import unittest
from datetime import datetime
from pathlib import Path

from inname import ecosysteem_gopro as gp
from inname.ecosysteem_gopro import (
    NOG_NA_TE_GAAN,
    OPTIES,
    GoProFout,
    accu_en_status,
    archiefprofiel,
    bevestigingsstand,
    bestandsgrootte_bewaken,
    beschrijf,
    datum_en_tijd_gelijk,
    geluid_vervangen,
    groothoek_vervorming,
    hoge_snelheid,
    kleurcorrectie,
    meerdere_actiecamera,
    meerdere_resoluties,
    meta_gegevens,
    naar_montage,
    onderwateropnames,
    snel_knippen,
    snelle_clips,
    sterke_beweging,
    uitleesprofiel,
    waterdicht_controleren,
    waterdruppels,
)


# ---------------------------------------------------------------------------
# Nagebouwde MP4
# ---------------------------------------------------------------------------

def _doos(typ: bytes, lading: bytes) -> bytes:
    """Een ISO-BMFF-doos: 32-bits lengte, vierletterig type en de lading."""
    return (len(lading) + 8).to_bytes(4, "big") + typ + lading


def _seconden_sinds_1904(jaar: int, maand: int, dag: int,
                         uur: int = 0, minuut: int = 0) -> int:
    """Seconden sinds 1904-01-01, zoals de MP4-tijd het bedoelt."""
    nulpunt = datetime(1904, 1, 1)
    moment = datetime(jaar, maand, dag, uur, minuut)
    return int((moment - nulpunt).total_seconds())


def _mvhd(creation: int, timescale: int, duur: int) -> bytes:
    """Een mvhd-versie-0-doos met creation_time, tijdschaal en duur."""
    lading = (b"\x00\x00\x00\x00" + creation.to_bytes(4, "big")
              + creation.to_bytes(4, "big") + timescale.to_bytes(4, "big")
              + duur.to_bytes(4, "big") + b"\x00" * 76)
    return _doos(b"mvhd", lading)


def _tkhd(breedte: int, hoogte: int) -> bytes:
    """Een tkhd-versie-0-doos met de beeldafmeting als 16.16-komma."""
    lading = (b"\x00\x00\x00\x00" + b"\x00" * 20 + b"\x00" * 52
              + int(breedte * 65536).to_bytes(4, "big")
              + int(hoogte * 65536).to_bytes(4, "big"))
    return _doos(b"tkhd", lading)


def _mdhd(timescale: int, duur: int) -> bytes:
    """Een mdhd-versie-0-doos met de mediatijdschaal."""
    lading = (b"\x00\x00\x00\x00" + b"\x00" * 4 + b"\x00" * 4
              + timescale.to_bytes(4, "big") + duur.to_bytes(4, "big")
              + b"\x00" * 4)
    return _doos(b"mdhd", lading)


def _hdlr(handler: bytes) -> bytes:
    """Een hdlr-doos met het handlertype (bijvoorbeeld 'vide' of 'soun')."""
    lading = b"\x00\x00\x00\x00" + b"\x00" * 4 + handler + b"\x00" * 12
    return _doos(b"hdlr", lading)


def _stsd(codec: bytes, met_colr: bool) -> bytes:
    """Een stsd-doos met één monster-ingang en optioneel een colr-vak."""
    invoer = codec + b"\x00" * 70
    if met_colr:
        # nclx, primair BT.709 (1), overdracht BT.709 (1), matrix BT.709 (1).
        invoer += _doos(b"colr", b"nclx" + (1).to_bytes(2, "big")
                        + (1).to_bytes(2, "big") + (1).to_bytes(2, "big") + b"\x80")
    invoer = (len(invoer) + 8).to_bytes(4, "big") + invoer
    lading = b"\x00\x00\x00\x00" + (1).to_bytes(4, "big") + invoer
    return _doos(b"stsd", lading)


def _stts(monsters: int, delta: int) -> bytes:
    """Een stts-doos met één reeks gelijke monsterduren."""
    lading = (b"\x00\x00\x00\x00" + (1).to_bytes(4, "big")
              + monsters.to_bytes(4, "big") + delta.to_bytes(4, "big"))
    return _doos(b"stts", lading)


def _trak(handler: bytes, *, breedte: int = 1920, hoogte: int = 1080,
          timescale: int = 30000, delta: int = 1001, monsters: int = 300,
          duur: int = 10010, met_colr: bool = True) -> bytes:
    """Een compleet spoor (video of geluid) voor de nagebouwde moov."""
    codec = b"avc1" if handler == b"vide" else b"mp4a"
    stbl = _doos(b"stbl", _stsd(codec, met_colr and handler == b"vide")
                 + _stts(monsters, delta))
    minf = _doos(b"minf", stbl)
    mdia = _doos(b"mdia", _mdhd(timescale, duur) + _hdlr(handler) + minf)
    kop = _tkhd(breedte, hoogte) if handler == b"vide" else _tkhd(0, 0)
    return _doos(b"trak", kop + mdia)


def maak_mp4(*, creation: int, breedte: int = 1920, hoogte: int = 1080,
             timescale: int = 30000, delta: int = 1001, monsters: int = 300,
             duur: int = 10010, met_geluid: bool = True,
             met_gpmf: bool = True, met_colr: bool = True,
             gpmf_sleutels: bytes = b"GPMF GPS5 GPSU STMP ACCL GYRO"
             ) -> bytes:
    """Bouw een nagebouwde GoPro-MP4 met dozen, geluidsspoor en GPMF-spoor."""
    traks = _trak(b"vide", breedte=breedte, hoogte=hoogte, timescale=timescale,
                  delta=delta, monsters=monsters, duur=duur, met_colr=met_colr)
    if met_geluid:
        traks += _trak(b"soun", timescale=48000, delta=1024, monsters=100, duur=duur)
    moov = _doos(b"moov", _mvhd(creation, timescale, duur) + traks)
    ftyp = _doos(b"ftyp", b"mp42" + b"\x00\x00\x02\x00" + b"mp42isom")
    mdat = _doos(b"mdat", (gpmf_sleutels if met_gpmf else b"") + b"\x00" * 64)
    return ftyp + moov + mdat


def maak_clipmap(*, gopro: bool = True, creation: int = _seconden_sinds_1904(2024, 6, 1, 10),
                 naam: str = "GH010001.MP4", breedte: int = 1920, hoogte: int = 1080,
                 timescale: int = 30000, delta: int = 1001, duur: int = 10010,
                 met_geluid: bool = True, met_gpmf: bool = True,
                 met_colr: bool = True) -> Path:
    """Bouw een nagebouwde GoPro-kaartmap met één clip in DCIM/100GOPRO."""
    basis = Path(tempfile.mkdtemp())
    if gopro:
        map_ = basis / "DCIM" / "100GOPRO"
    else:
        map_ = basis / "rommel"
    map_.mkdir(parents=True)
    inhoud = maak_mp4(creation=creation, breedte=breedte, hoogte=hoogte,
                      timescale=timescale, delta=delta, duur=duur, met_geluid=met_geluid,
                      met_gpmf=met_gpmf, met_colr=met_colr)
    (map_ / naam).write_bytes(inhoud)
    return basis


class BestandsnaamTest(unittest.TestCase):
    def test_parseert_hoofdstuk_en_clipnummer(self) -> None:
        uit = gp._parse_gopro_naam("GH010001.MP4")
        self.assertEqual(uit["voorvoegsel"], "GH")
        self.assertEqual(uit["hoofdstuk"], "01")
        self.assertEqual(uit["nummer"], "0001")

    def test_gopr_heeft_geen_hoofdstuk(self) -> None:
        uit = gp._parse_gopro_naam("GOPR0007.MP4")
        self.assertEqual(uit["voorvoegsel"], "GOPR")
        self.assertEqual(uit["hoofdstuk"], "")
        self.assertEqual(uit["nummer"], "0007")

    def test_onbekende_naam_geeft_niets(self) -> None:
        self.assertIsNone(gp._parse_gopro_naam("film.mkv"))


class MeerdereActiecameraTest(unittest.TestCase):
    def test_zet_clips_op_opnametijd(self) -> None:
        basis = maak_clipmap()
        uit = meerdere_actiecamera(basis)
        self.assertEqual(uit["status"], "samengevoegd")
        self.assertEqual(uit["gesorteerd"], ["GH010001.MP4"])
        self.assertTrue(uit["bewijs"])

    def test_lege_map_is_leeg(self) -> None:
        basis = Path(tempfile.mkdtemp())
        uit = meerdere_actiecamera(basis)
        self.assertEqual(uit["status"], "leeg")


class SterkeBewegingTest(unittest.TestCase):
    def test_herkent_het_bewegingsspoor(self) -> None:
        basis = maak_clipmap()
        uit = sterke_beweging(basis)
        self.assertEqual(uit["status"], "klaar_voor_stabilisatie")
        self.assertIn("GYRO", uit["clips"][0]["bewegingsspoor"])

    def test_zonder_gpmf_is_onbekend(self) -> None:
        basis = maak_clipmap(met_gpmf=False)
        uit = sterke_beweging(basis)
        self.assertEqual(uit["status"], "onbekend")

    def test_lege_map_is_leeg(self) -> None:
        uit = sterke_beweging(Path(tempfile.mkdtemp()))
        self.assertEqual(uit["status"], "leeg")


class OnderwateropnamesTest(unittest.TestCase):
    def test_scheidt_onderwaterclips(self) -> None:
        uit = onderwateropnames([{"naam": "a.MP4", "onderwater": True},
                                 {"naam": "b.MP4", "onderwater": False}])
        self.assertEqual(uit["status"], "gescheiden")
        self.assertEqual(uit["onderwater"], ["a.MP4"])
        self.assertEqual(uit["boven_water"], ["b.MP4"])

    def test_zonder_markering_wordt_niets_verzonnen(self) -> None:
        uit = onderwateropnames([{"naam": "a.MP4"}])
        self.assertEqual(uit["status"], "geen")
        self.assertEqual(uit["zonder_markering"], ["a.MP4"])


class GroothoekVervormingTest(unittest.TestCase):
    def test_meet_de_beeldafmeting(self) -> None:
        basis = maak_clipmap(breedte=3840, hoogte=2160)
        uit = groothoek_vervorming(basis)
        self.assertEqual(uit["status"], "gemeten")
        self.assertEqual((uit["clips"][0]["breedte"], uit["clips"][0]["hoogte"]),
                         (3840, 2160))

    def test_lege_map_is_leeg(self) -> None:
        uit = groothoek_vervorming(Path(tempfile.mkdtemp()))
        self.assertEqual(uit["status"], "leeg")


class AccuEnStatusTest(unittest.TestCase):
    def test_leest_dat_een_clip_is_afgesloten(self) -> None:
        basis = maak_clipmap()
        uit = accu_en_status(basis, accu={"GH010001.MP4": 87})
        self.assertEqual(uit["status"], "gelezen")
        self.assertEqual(uit["afgebroken"], [])
        self.assertEqual(uit["clips"][0]["accu"], 87)

    def test_clip_zonder_moov_is_afgebroken(self) -> None:
        basis = Path(tempfile.mkdtemp())
        map_ = basis / "DCIM" / "100GOPRO"
        map_.mkdir(parents=True)
        (map_ / "GH010001.MP4").write_bytes(b"ftyp" + b"\x00" * 40)
        uit = accu_en_status(basis)
        self.assertEqual(uit["status"], "afgebroken")
        self.assertEqual(uit["afgebroken"], ["GH010001.MP4"])

    def test_lege_map_is_leeg(self) -> None:
        uit = accu_en_status(Path(tempfile.mkdtemp()))
        self.assertEqual(uit["status"], "leeg")


class HogeSnelheidTest(unittest.TestCase):
    def test_herkent_off_speed(self) -> None:
        # 240 fps: tijdschaal 240000, duur 1000 per monster.
        basis = maak_clipmap(timescale=240000, delta=1000)
        uit = hoge_snelheid(basis, project_fps=25)
        self.assertEqual(uit["status"], "gevonden")
        self.assertEqual(uit["vertraagd"][0]["opname_fps"], 240.0)
        self.assertEqual(uit["vertraagd"][0]["vertraging"], 9.6)

    def test_normale_snelheid_is_geen_off_speed(self) -> None:
        basis = maak_clipmap(timescale=24000, delta=1001)
        uit = hoge_snelheid(basis, project_fps=25)
        self.assertEqual(uit["status"], "geen")

    def test_lege_map_is_leeg(self) -> None:
        uit = hoge_snelheid(Path(tempfile.mkdtemp()))
        self.assertEqual(uit["status"], "leeg")


class GeluidVervangenTest(unittest.TestCase):
    def test_markeert_een_clip_met_geluid(self) -> None:
        basis = maak_clipmap(met_geluid=True)
        uit = geluid_vervangen(basis)
        self.assertEqual(uit["status"], "markeren")
        self.assertEqual(uit["te_vervangen"], ["GH010001.MP4"])

    def test_zonder_geluid_niets_te_vervangen(self) -> None:
        basis = maak_clipmap(met_geluid=False)
        uit = geluid_vervangen(basis)
        self.assertEqual(uit["status"], "geen")

    def test_lege_map_is_leeg(self) -> None:
        uit = geluid_vervangen(Path(tempfile.mkdtemp()))
        self.assertEqual(uit["status"], "leeg")


class BevestigingsstandTest(unittest.TestCase):
    def test_groepeert_op_stand(self) -> None:
        uit = bevestigingsstand([{"naam": "a.MP4", "stand": "helm"},
                                 {"naam": "b.MP4", "stand": "borst"}])
        self.assertEqual(uit["status"], "gegroepeerd")
        self.assertEqual(uit["per_stand"]["helm"], ["a.MP4"])

    def test_zonder_stand_is_onbekend(self) -> None:
        uit = bevestigingsstand([{"naam": "a.MP4"}])
        self.assertEqual(uit["status"], "onbekend")
        self.assertEqual(uit["zonder_stand"], ["a.MP4"])


class DatumEnTijdGelijkTest(unittest.TestCase):
    def test_meldt_een_klokafwijking_tussen_camera(self) -> None:
        basis = Path(tempfile.mkdtemp())
        map_ = basis / "DCIM" / "100GOPRO"
        map_.mkdir(parents=True)
        (map_ / "GH010001.MP4").write_bytes(
            maak_mp4(creation=_seconden_sinds_1904(2024, 6, 1, 10, 0)))
        (map_ / "GX010001.MP4").write_bytes(
            maak_mp4(creation=_seconden_sinds_1904(2024, 6, 1, 10, 0) + 12))
        uit = datum_en_tijd_gelijk(basis)
        self.assertEqual(uit["status"], "gelijk_te_zetten")
        self.assertEqual(uit["afwijking_s"], 12)

    def test_een_camera_is_niet_na_te_rekenen(self) -> None:
        basis = maak_clipmap()
        uit = datum_en_tijd_gelijk(basis)
        self.assertEqual(uit["status"], "onbekend")

    def test_lege_map_is_leeg(self) -> None:
        uit = datum_en_tijd_gelijk(Path(tempfile.mkdtemp()))
        self.assertEqual(uit["status"], "leeg")


class SnelleClipsTest(unittest.TestCase):
    def test_kiest_een_korte_clip(self) -> None:
        # duur 10 s bij tijdschaal 1000.
        basis = maak_clipmap(timescale=1000, delta=33, duur=9900, naam="GH010001.MP4")
        uit = snelle_clips(basis, max_seconden=30)
        self.assertEqual(uit["status"], "gevonden")
        self.assertEqual(uit["korte_clips"][0]["bestand"], "GH010001.MP4")

    def test_lange_clip_wordt_niet_gekozen(self) -> None:
        basis = maak_clipmap(timescale=1000, duur=120000)
        uit = snelle_clips(basis, max_seconden=30)
        self.assertEqual(uit["status"], "geen")

    def test_lege_map_is_leeg(self) -> None:
        uit = snelle_clips(Path(tempfile.mkdtemp()))
        self.assertEqual(uit["status"], "leeg")


class KleurcorrectieTest(unittest.TestCase):
    def test_leest_het_colr_vak(self) -> None:
        basis = maak_clipmap()
        uit = kleurcorrectie(basis)
        self.assertEqual(uit["status"], "gevonden")
        self.assertEqual(uit["clips"][0]["kleurcodering"]["primair"], "BT.709")

    def test_zonder_colr_is_onbekend(self) -> None:
        basis = maak_clipmap(met_colr=False)
        uit = kleurcorrectie(basis)
        self.assertEqual(uit["status"], "onbekend")

    def test_lege_map_is_leeg(self) -> None:
        uit = kleurcorrectie(Path(tempfile.mkdtemp()))
        self.assertEqual(uit["status"], "leeg")


class WaterdruppelsTest(unittest.TestCase):
    def test_markeert_een_clip_met_druppels(self) -> None:
        uit = waterdruppels([{"naam": "a.MP4", "druppels": True}])
        self.assertEqual(uit["status"], "gemarkeerd")
        self.assertEqual(uit["te_hercontroleren"][0]["bestand"], "a.MP4")

    def test_met_tijdstippen_wordt_gemarkeerd(self) -> None:
        uit = waterdruppels([{"naam": "a.MP4", "tijdstippen": [12.5]}])
        self.assertEqual(uit["te_hercontroleren"][0]["tijdstippen"], [12.5])

    def test_zonder_markering_is_geen(self) -> None:
        uit = waterdruppels([{"naam": "a.MP4"}])
        self.assertEqual(uit["status"], "geen")
        self.assertEqual(uit["zonder_markering"], ["a.MP4"])


class MeerdereResolutiesTest(unittest.TestCase):
    def test_scheidt_twee_resoluties(self) -> None:
        basis = Path(tempfile.mkdtemp())
        map_ = basis / "DCIM" / "100GOPRO"
        map_.mkdir(parents=True)
        (map_ / "GH010001.MP4").write_bytes(maak_mp4(creation=100, breedte=3840, hoogte=2160))
        (map_ / "GH010002.MP4").write_bytes(maak_mp4(creation=100, breedte=1920, hoogte=1080))
        uit = meerdere_resoluties(basis)
        self.assertEqual(uit["status"], "gescheiden")
        self.assertIn("3840x2160", uit["per_resolutie"])
        self.assertIn("1920x1080", uit["per_resolutie"])

    def test_lege_map_is_leeg(self) -> None:
        uit = meerdere_resoluties(Path(tempfile.mkdtemp()))
        self.assertEqual(uit["status"], "leeg")


class MetaGegevensTest(unittest.TestCase):
    def test_ziet_het_gpmf_spoor(self) -> None:
        basis = maak_clipmap()
        uit = meta_gegevens(basis)
        self.assertEqual(uit["status"], "telemetrie_aanwezig")
        self.assertIn("GPS5", uit["clips"][0]["sleutels"])

    def test_neemt_aangeleverde_waarde_over(self) -> None:
        basis = maak_clipmap()
        uit = meta_gegevens(basis, telemetrie={"GH010001.MP4": {"snelheid": 12.3,
                                                                "hoogte": 340}})
        self.assertEqual(uit["status"], "gevonden")
        self.assertEqual(uit["clips"][0]["hoogte"], 340)

    def test_zonder_gpmf_is_onbekend(self) -> None:
        basis = maak_clipmap(met_gpmf=False)
        uit = meta_gegevens(basis)
        self.assertEqual(uit["status"], "onbekend")


class SnelKnippenTest(unittest.TestCase):
    def test_maakt_een_uitknipvenster(self) -> None:
        uit = snel_knippen([{"bestand": "a.MP4", "tijdstip": 10.0}], marge_s=2)
        self.assertEqual(uit["status"], "geknipt")
        self.assertEqual((uit["vensters"][0]["van_s"], uit["vensters"][0]["tot_s"]),
                         (8.0, 12.0))

    def test_zonder_geldig_tijdstip_is_leeg(self) -> None:
        uit = snel_knippen([{"bestand": "a.MP4", "tijdstip": "geen"}])
        self.assertEqual(uit["status"], "leeg")
        self.assertEqual(len(uit["zonder_tijdstip"]), 1)


class BestandsgrootteBewakenTest(unittest.TestCase):
    def test_telt_de_bestanden_op(self) -> None:
        basis = maak_clipmap()
        uit = bestandsgrootte_bewaken(basis)
        self.assertEqual(uit["status"], "in_orde")
        self.assertGreater(uit["totaal_bytes"], 0)
        self.assertEqual(uit["clips"][0]["bestand"], "GH010001.MP4")

    def test_boven_de_drempel_waarschuwt(self) -> None:
        basis = maak_clipmap()
        uit = bestandsgrootte_bewaken(basis, drempel_gb=0.0000001)
        self.assertEqual(uit["status"], "waarschuwing")

    def test_lege_map_is_leeg(self) -> None:
        uit = bestandsgrootte_bewaken(Path(tempfile.mkdtemp()))
        self.assertEqual(uit["status"], "leeg")


class WaterdichtControlerenTest(unittest.TestCase):
    def test_koppelt_de_vastelijst(self) -> None:
        uit = waterdicht_controleren("Documentaire X")
        self.assertEqual(uit["status"], "gekoppeld")
        self.assertTrue(uit["controlelijst"])

    def test_bewaart_de_lijst(self) -> None:
        basis = Path(tempfile.mkdtemp())
        pad = basis / "waterdicht.json"
        uit = waterdicht_controleren("X", items=["Test de sluiting"], opslaan_pad=pad)
        self.assertEqual(uit["status"], "bewaard")
        gegevens = json.loads(pad.read_text(encoding="utf-8"))
        self.assertEqual(gegevens["controlelijst"], ["Test de sluiting"])


class UitleesprofielTest(unittest.TestCase):
    def test_geeft_het_profiel_van_een_bekend_model(self) -> None:
        uit = uitleesprofiel("HERO11 Black")
        self.assertEqual(uit["status"], "gevonden")
        self.assertIn(".MP4", uit["video"])

    def test_onbekend_model_geeft_veilig_advies(self) -> None:
        uit = uitleesprofiel("Onbekend Model X")
        self.assertEqual(uit["status"], "onbekend")
        self.assertIn("hele kaart", uit["advies"][0])


class NaarMontageTest(unittest.TestCase):
    def test_schrijft_een_aanhaaklijst(self) -> None:
        basis = maak_clipmap()
        doel = basis / "montage.csv"
        bestanden = [{"naam": p.name, "pad": p} for p in basis.rglob("*.MP4")]
        uit = naar_montage(bestanden, doel_pad=doel)
        self.assertEqual(uit["status"], "geschreven")
        inhoud = doel.read_text(encoding="utf-8")
        self.assertIn("GH010001.MP4", inhoud)
        self.assertIn("2024-06-01 10:00:00 UTC", inhoud)

    def test_zonder_bestanden_is_de_lijst_leeg(self) -> None:
        basis = Path(tempfile.mkdtemp())
        uit = naar_montage([], doel_pad=basis / "leeg.csv")
        self.assertEqual(uit["status"], "leeg")


class ArchiefprofielTest(unittest.TestCase):
    def test_rekent_de_bewaar_termijn_uit(self) -> None:
        uit = archiefprofiel("Actieshoot", opname_datum="2024-06-01",
                             bewaartermijn_jaren=3)
        self.assertEqual(uit["bewaren_tot"], "2027-06-01")
        self.assertEqual(uit["opname_datum"], "2024-06-01")

    def test_ongeldige_datum_faalt_met_uitleg(self) -> None:
        with self.assertRaises(GoProFout):
            archiefprofiel("X", opname_datum="geen-datum")


class BoekhoudingTest(unittest.TestCase):
    def test_alle_twintig_opties_hebben_een_functie(self) -> None:
        self.assertEqual(len(OPTIES), 20)
        self.assertEqual([n for n, _, _ in OPTIES], list(range(761, 781)))
        for _, _, functie in OPTIES:
            self.assertTrue(callable(getattr(gp, functie)), functie)

    def test_nog_na_te_gaan_noemt_de_reden(self) -> None:
        self.assertTrue(NOG_NA_TE_GAAN)
        for punt in NOG_NA_TE_GAAN:
            self.assertTrue(punt["onderwerp"])
            self.assertTrue(punt["waarom"])

    def test_beschrijf_bevat_alle_namen(self) -> None:
        tekst = beschrijf()
        for _, _, functie in OPTIES:
            self.assertIn(functie, tekst)


def _korte_status(uit: dict) -> str:
    """Kleine helper om de status uit een resultaatdict te halen."""
    return uit["status"]


if __name__ == "__main__":  # pragma: no cover
    unittest.main()
