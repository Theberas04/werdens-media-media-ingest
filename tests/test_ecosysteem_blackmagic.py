"""Tests voor het Blackmagic-camera-ecosysteem (500-boek 741-760).

Er wordt met een nagebouwde kaartmap in een tijdelijk mapje gewerkt: nepgemaakte
``.braw``-bestanden met de echte BRAW-handtekening en een BRAW-beeldkop waaruit de
breedte en hoogte te lezen zijn, plus een ``.sidecar`` in leesbare JSON. Zo wordt
bewezen dat elke functie echt in de kaart, de kop of de sidecar kijkt en niets gokt.
"""
from __future__ import annotations

import json
import tempfile
import unittest
from pathlib import Path

from inname import ecosysteem_blackmagic as bm
from inname.ecosysteem_blackmagic import (
    BRAW_KOP,
    BRAW_MDAT,
    NOG_NA_TE_GAAN,
    OPTIES,
    BlackmagicFout,
    archiefprofiel,
    audiosporen,
    beeldstijlen,
    beschrijf,
    body_scheiden,
    firmware_melding,
    firmware_noteren,
    herken_braw,
    herken_profiel,
    kaarten_spiegelen,
    kleurruimte_bewaken,
    lensgegevens,
    lichte_versies,
    menuprofiel,
    naar_montage,
    opname_tijdstip,
    raw_naar_eindformaat,
    ruisbeoordeling,
    sensorformaat,
    uitleesprofiel,
    vertraagde_beelden,
)


def maak_braw(breedte: int = 4640, hoogte: int = 1952) -> bytes:
    """Een nagebouwd .braw: handtekening, mdat en de beeldkop op 0x100."""
    kop = bytearray(BRAW_KOP + bytes.fromhex("18930f") + BRAW_MDAT)
    kop += b"\x00" * (0x100 - len(kop))
    kop += b"braw"
    kop += (0x11300).to_bytes(4, "big")   # lengte van het beeld
    kop += bytes.fromhex("0108")           # kolommen/rijen-veld
    kop += bytes.fromhex("081f")
    kop += breedte.to_bytes(2, "big")
    kop += hoogte.to_bytes(2, "big")
    return bytes(kop)


def maak_kaartmap(met_braw: bool = True,
                  met_sidecar: bool = True) -> Path:
    """Bouw een nagebouwde Blackmagic-kaartmap in een tijdelijk mapje."""
    basis = Path(tempfile.mkdtemp())
    dcim = basis / "DCIM" / "100BMD"
    dcim.mkdir(parents=True)
    (basis / "STILLS").mkdir()
    braw_pad = dcim / "A001_08151512_C001.braw"
    if met_braw:
        braw_pad.write_bytes(maak_braw())
    if met_sidecar:
        (dcim / "A001_08151512_C001.sidecar").write_text(json.dumps({
            "model": "Pocket Cinema Camera 6K G2",
            "color_space": "Blackmagic Design Film Gen 5",
            "gamma": "BMD Film Gen 5",
            "iris": 2.8,
            "focal_length": 35,
            "focus_distance": 1.2,
            "white_balance": 5600,
            "tint": 10,
        }), encoding="utf-8")
    return basis


class HerkenProfielTest(unittest.TestCase):
    def test_herkent_een_blackmagic_kaart(self) -> None:
        basis = maak_kaartmap()
        uit = herken_profiel(basis)
        self.assertEqual(uit["status"], "herkend")
        self.assertEqual(uit["profiel"], "Blackmagic")
        self.assertTrue(uit["bewijs"])

    def test_lege_map_is_onbekend(self) -> None:
        basis = Path(tempfile.mkdtemp())
        uit = herken_profiel(basis)
        self.assertEqual(uit["status"], "onbekend")
        self.assertEqual(uit["bewijs"], [])

    def test_niet_bestaande_map_faalt_met_uitleg(self) -> None:
        with self.assertRaises(BlackmagicFout):
            herken_profiel("/bestaat/niet/xyz")


class HerkenBrawTest(unittest.TestCase):
    def test_bevestigt_braw_aan_de_kop(self) -> None:
        basis = maak_kaartmap()
        pad = next(basis.rglob("*.braw"))
        uit = herken_braw(pad)
        self.assertEqual(uit["status"], "bevestigd")
        self.assertTrue(uit["braw"])

    def test_hernoemd_bestand_is_onbevestigd(self) -> None:
        basis = Path(tempfile.mkdtemp())
        pad = basis / "nep.braw"
        pad.write_bytes(b"geen echte braw-kop hier" + b"\x00" * 32)
        uit = herken_braw(pad)
        self.assertEqual(uit["status"], "onbevestigd")
        self.assertFalse(uit["braw"])

    def test_leeg_bestand_is_onbekend(self) -> None:
        basis = Path(tempfile.mkdtemp())
        pad = basis / "leeg.braw"
        pad.write_bytes(b"")
        uit = herken_braw(pad)
        self.assertEqual(uit["status"], "onbekend")


class OpnameTijdstipTest(unittest.TestCase):
    def test_leest_maand_dag_uur_minuut(self) -> None:
        uit = opname_tijdstip("A001_08151512_C001.braw")
        self.assertEqual(uit["status"], "gevonden")
        self.assertEqual((uit["maand"], uit["dag"], uit["uur"], uit["minuut"]),
                         (8, 15, 15, 12))
        self.assertEqual(uit["tijdstip"], "08-15 15:12")
        self.assertIsNone(uit["jaar"])

    def test_haalt_het_jaar_uit_de_schrijfdatum(self) -> None:
        basis = maak_kaartmap()
        pad = next(basis.rglob("*.braw"))
        uit = opname_tijdstip(pad)
        self.assertIsNotNone(uit["jaar"])

    def test_ongeldige_stempel_wordt_gemeld(self) -> None:
        uit = opname_tijdstip("A001_99999999_C001.braw")
        self.assertEqual(uit["status"], "onbekend")

    def test_geen_braw_naam_is_onbekend(self) -> None:
        uit = opname_tijdstip("gewoon-bestand.mov")
        self.assertEqual(uit["status"], "onbekend")


class KaartenSpiegelenTest(unittest.TestCase):
    def test_twee_gelijke_lezingen_komen_overeen(self) -> None:
        basis = maak_kaartmap()
        uit = kaarten_spiegelen(basis)
        self.assertEqual(uit["status"], "gelijk")
        self.assertEqual(uit["afwijkend"], [])

    def test_ontbrekend_bestand_op_de_spiegel_wordt_gemeld(self) -> None:
        eerste = maak_kaartmap()
        tweede = maak_kaartmap(met_sidecar=False)
        uit = kaarten_spiegelen(eerste, tweede_lezer=tweede)
        self.assertEqual(uit["status"], "afwijkend")
        self.assertTrue(uit["afwijkend"])


class MenuprofielTest(unittest.TestCase):
    def test_bewaart_en_leest_een_profiel(self) -> None:
        basis = Path(tempfile.mkdtemp())
        pad = basis / "menu.json"
        profiel = {"model": "URSA Cine 12K", "fps": 25, "codec": "BRAW 5:1"}
        uit = menuprofiel(profiel, opslaan_pad=pad)
        self.assertEqual(uit["status"], "bewaard")
        self.assertTrue(pad.is_file())
        terug = menuprofiel(opslaan_pad=pad)
        self.assertEqual(terug["status"], "gelezen")
        self.assertEqual(terug["instellingen"]["fps"], 25)

    def test_zonder_profiel_zegt_dat_het_niet_kan(self) -> None:
        uit = menuprofiel()
        self.assertEqual(uit["status"], "onbekend")
        self.assertIn("niet op de kaart", uit["reden"])

    def test_bewaren_zonder_pad_faalt(self) -> None:
        with self.assertRaises(BlackmagicFout):
            menuprofiel({"model": "x"})


class AudiosporenTest(unittest.TestCase):
    def test_koppelt_sporen_aan_de_scene(self) -> None:
        clips = [{"naam": "A001_08151512_C001.braw", "sporen": ["stereo"]},
                 {"naam": "A001_08151512_C001.braw", "sporen": ["iso1"]}]
        uit = audiosporen(clips)
        self.assertEqual(uit["status"], "gekoppeld")
        self.assertEqual(uit["scenes"]["A001_08151512_C001"], ["iso1", "stereo"])

    def test_kaartmap_meldt_dat_de_kop_niets_geeft(self) -> None:
        basis = maak_kaartmap()
        uit = audiosporen(basis)
        self.assertEqual(uit["status"], "onbekend")
        self.assertIn("SDK", uit["reden"])

    def test_clip_zonder_sporen_wordt_apart_gemeld(self) -> None:
        uit = audiosporen([{"naam": "a.braw"}])
        self.assertEqual(uit["zonder_sporen"], ["a.braw"])


class LichteVersiesTest(unittest.TestCase):
    def test_koppelt_een_lichte_versie_aan_het_origineel(self) -> None:
        basis = maak_kaartmap()
        dcim = next(basis.rglob("100BMD"))
        (dcim / "A001_08151512_C001.mov").write_bytes(b"\x00\x00\x00\x18ftypqt  ")
        uit = lichte_versies(basis)
        self.assertEqual(uit["koppels"][0]["origineel"], "A001_08151512_C001.braw")
        self.assertEqual(uit["zonder_lichte_versie"], [])

    def test_zonder_lichte_versie_wordt_gemeld(self) -> None:
        basis = maak_kaartmap()
        uit = lichte_versies(basis)
        self.assertEqual(uit["status"], "onbekend")
        self.assertEqual(uit["zonder_lichte_versie"],
                         ["A001_08151512_C001.braw"])


class LensgegevensTest(unittest.TestCase):
    def test_leest_de_lensgegevens_uit_de_sidecar(self) -> None:
        basis = maak_kaartmap()
        uit = lensgegevens(basis)
        self.assertEqual(uit["status"], "gevonden")
        self.assertEqual(uit["gegevens"]["brandpuntsafstand"], 35)
        self.assertEqual(uit["gegevens"]["iris"], 2.8)

    def test_zonder_sidecar_is_onbekend(self) -> None:
        basis = maak_kaartmap(met_sidecar=False)
        uit = lensgegevens(basis)
        self.assertEqual(uit["status"], "onbekend")

    def test_sidecar_zonder_lenssleutels_wordt_gemeld(self) -> None:
        basis = Path(tempfile.mkdtemp())
        (basis / "A.sidecar").write_text(json.dumps({"projectName": "test"}),
                                         encoding="utf-8")
        uit = lensgegevens(basis)
        self.assertEqual(uit["status"], "onbekend")


class FirmwareNoterenTest(unittest.TestCase):
    def test_leest_de_versie_uit_metadata(self) -> None:
        uit = firmware_noteren({"firmwareversie": "8.1"})
        self.assertEqual(uit["status"], "gevonden")
        self.assertEqual(uit["firmware"], "8.1")

    def test_zonder_versie_zegt_dat_het_niet_kan(self) -> None:
        uit = firmware_noteren({})
        self.assertEqual(uit["status"], "onbekend")
        self.assertIsNone(uit["firmware"])


class VertraagdeBeeldenTest(unittest.TestCase):
    def test_herkent_off_speed_boven_de_projectsnelheid(self) -> None:
        clips = [{"naam": "normaal.braw", "opname_fps": 25},
                 {"naam": "traag.braw", "opname_fps": 100}]
        uit = vertraagde_beelden(clips, project_fps=25)
        self.assertEqual([c["naam"] for c in uit["vertraagd"]], ["traag.braw"])
        self.assertEqual(uit["vertraagd"][0]["vertraging"], 4.0)

    def test_zonder_off_speed_is_de_groep_leeg(self) -> None:
        uit = vertraagde_beelden([{"naam": "a.braw", "opname_fps": 25}], project_fps=25)
        self.assertEqual(uit["status"], "geen")


class SensorformaatTest(unittest.TestCase):
    def test_leest_breedte_en_hoogte_uit_de_beeldkop(self) -> None:
        basis = maak_kaartmap()
        uit = sensorformaat(basis)
        self.assertEqual(uit["status"], "gevonden")
        self.assertEqual((uit["breedte"], uit["hoogte"]), (4640, 1952))

    def test_zonder_braw_is_onbekend(self) -> None:
        basis = maak_kaartmap(met_braw=False)
        uit = sensorformaat(basis)
        self.assertEqual(uit["status"], "onbekend")

    def test_zonder_beeldkop_wordt_gemeld(self) -> None:
        basis = Path(tempfile.mkdtemp())
        pad = basis / "A001_08151512_C001.braw"
        pad.write_bytes(BRAW_KOP + bytes.fromhex("18930f") + BRAW_MDAT + b"\x00" * 32)
        uit = sensorformaat(pad)
        self.assertEqual(uit["status"], "onbekend")


class BodyScheidenTest(unittest.TestCase):
    def test_scheidt_twee_bodies(self) -> None:
        basis = maak_kaartmap()
        dcim = next(basis.rglob("100BMD"))
        (dcim / "B001_08151512_C001.braw").write_bytes(maak_braw())
        uit = body_scheiden(basis)
        self.assertEqual(uit["status"], "gescheiden")
        self.assertIn("A001", uit["per_body"])
        self.assertIn("B001", uit["per_body"])

    def test_afwijkende_naam_is_onbekend(self) -> None:
        basis = Path(tempfile.mkdtemp())
        (basis / "rommel.braw").write_bytes(maak_braw())
        uit = body_scheiden(basis)
        self.assertEqual(uit["onbekend"], ["rommel.braw"])


class RuisbeoordelingTest(unittest.TestCase):
    def test_hoge_iso_geeft_een_waarschuwing(self) -> None:
        uit = ruisbeoordeling(12800)
        self.assertEqual(uit["ruisklasse"], "hoog")
        self.assertTrue(uit["waarschuwing"])

    def test_lage_iso_is_laag(self) -> None:
        uit = ruisbeoordeling(800)
        self.assertEqual(uit["ruisklasse"], "laag")

    def test_zonder_iso_wordt_niet_beoordeeld(self) -> None:
        uit = ruisbeoordeling(None)
        self.assertEqual(uit["status"], "onbekend")


class BeeldstijlenTest(unittest.TestCase):
    def test_leest_kleurruimte_en_gamma_uit_de_sidecar(self) -> None:
        basis = maak_kaartmap()
        uit = beeldstijlen(basis)
        self.assertEqual(uit["status"], "gevonden")
        self.assertIn("Gen 5", uit["kleurruimte"])

    def test_zonder_sidecar_is_onbekend(self) -> None:
        basis = maak_kaartmap(met_sidecar=False)
        uit = beeldstijlen(basis)
        self.assertEqual(uit["status"], "onbekend")


class FirmwareMeldingTest(unittest.TestCase):
    def test_meldt_een_nieuwere_versie(self) -> None:
        uit = firmware_melding({"URSA Cine 12K": "9.0"}, huidig={"URSA Cine 12K": "8.1"})
        self.assertEqual(uit["status"], "update")
        self.assertEqual(uit["bij_te_werken"], ["URSA Cine 12K"])

    def test_zonder_huidige_versie_geen_valse_update(self) -> None:
        uit = firmware_melding({"URSA Cine 12K": "9.0"})
        self.assertIsNone(uit["modellen"][0]["update"])


class UitleesprofielTest(unittest.TestCase):
    def test_geeft_het_profiel_van_een_bekend_model(self) -> None:
        uit = uitleesprofiel("URSA Cine 12K")
        self.assertEqual(uit["status"], "gevonden")
        self.assertIn(".braw", uit["bestandsvormen"])

    def test_onbekend_model_geeft_veilig_advies(self) -> None:
        uit = uitleesprofiel("Onbekend Model X")
        self.assertEqual(uit["status"], "onbekend")
        self.assertIn("hele kaart", uit["advies"][0])


class NaarMontageTest(unittest.TestCase):
    def test_schrijft_een_aanhaaklijst(self) -> None:
        basis = maak_kaartmap()
        doel = basis / "montage.csv"
        bestanden = [p.name for p in basis.rglob("*.braw")]
        uit = naar_montage(bestanden, doel_pad=doel)
        self.assertEqual(uit["status"], "geschreven")
        inhoud = doel.read_text(encoding="utf-8")
        self.assertIn("A001_08151512_C001.braw", inhoud)

    def test_zonder_bestanden_is_de_lijst_leeg(self) -> None:
        basis = Path(tempfile.mkdtemp())
        uit = naar_montage([], doel_pad=basis / "leeg.csv")
        self.assertEqual(uit["status"], "leeg")


class ArchiefprofielTest(unittest.TestCase):
    def test_rekent_de_bewaar_termijn_uit(self) -> None:
        uit = archiefprofiel("Documentaire X", opname_datum="2024-06-01",
                             bewaartermijn_jaren=5)
        self.assertEqual(uit["bewaren_tot"], "2029-06-01")
        self.assertEqual(uit["opname_datum"], "2024-06-01")

    def test_ongeldige_datum_faalt_met_uitleg(self) -> None:
        with self.assertRaises(BlackmagicFout):
            archiefprofiel("X", opname_datum="geen-datum")


class RawNaarEindformaatTest(unittest.TestCase):
    def test_geeft_een_recept_en_behoudt_het_origineel(self) -> None:
        uit = raw_naar_eindformaat(doel="ProRes 422 HQ")
        self.assertEqual(uit["status"], "recept")
        self.assertIn("originele", " ".join(uit["stappen"]))

    def test_onbekend_eindformaat_faalt(self) -> None:
        with self.assertRaises(BlackmagicFout):
            raw_naar_eindformaat(doel="Iets Raars")


class KleurruimteBewakenTest(unittest.TestCase):
    def test_waarschuwt_bij_verlies_naar_rec709(self) -> None:
        uit = kleurruimte_bewaken("BMD Film Gen 5", "Rec.709")
        self.assertEqual(uit["status"], "verlies")
        self.assertTrue(uit["verlies"])

    def test_even_wijd_of_wijder_is_veilig(self) -> None:
        uit = kleurruimte_bewaken("Rec.709", "Rec.2020")
        self.assertEqual(uit["status"], "veilig")

    def test_onbekende_kleurruimte_zegt_niets(self) -> None:
        uit = kleurruimte_bewaken("Onbekend", "Rec.709")
        self.assertEqual(uit["status"], "onbekend")


class BoekhoudingTest(unittest.TestCase):
    def test_alle_twintig_opties_hebben_een_functie(self) -> None:
        self.assertEqual(len(OPTIES), 20)
        self.assertEqual([n for n, _, _ in OPTIES], list(range(741, 761)))
        for _, _, functie in OPTIES:
            self.assertTrue(callable(getattr(bm, functie)), functie)

    def test_nog_na_te_gaan_noemt_de_reden(self) -> None:
        self.assertTrue(NOG_NA_TE_GAAN)
        for punt in NOG_NA_TE_GAAN:
            self.assertTrue(punt["onderwerp"])
            self.assertTrue(punt["waarom"])

    def test_beschrijf_bevat_alle_namen(self) -> None:
        tekst = beschrijf()
        for _, _, functie in OPTIES:
            self.assertIn(functie, tekst)


if __name__ == "__main__":  # pragma: no cover
    unittest.main()
