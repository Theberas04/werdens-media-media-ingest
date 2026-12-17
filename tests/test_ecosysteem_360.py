"""Tests voor het 360-graden- en immersieve ecosysteem (500-boek groep AP, opties 801-820).

Er wordt met een nagemáákte bolkaart gewerkt (``tempfile``): echte MP4-dozen (ISO BMFF)
met de Spherical Video V2-metagegevens — ``sv3d``/``proj``/``equi`` voor de projectie,
``prhd`` voor de stand, ``st3d``/``sthd`` voor de stereostand en ``SA3D`` voor ruimtelijk
geluid — plus de eigen bestandsvormen van de merken (Insta360 ``.insv`` met twee lenzen,
GoPro Max ``.360``, een gestikte MP4). Zo wordt bewezen dat de functies werkelijk in het
materiaal kijken en niet gokken. Elke functie wordt zowel op het goede geval als op het
ontbrekende geval getoetst: ontbreken de gegevens, dan moet de uitkomst met zoveel
woorden zeggen dat iets niet vast te stellen is — en nooit een waarde verzinnen.
"""
from __future__ import annotations

import tempfile
import unittest
from pathlib import Path

from inname import ecosysteem_360
from inname.ecosysteem_360 import (
    BOL_FORMATEN,
    NOG_NA_TE_GAAN,
    OPTIES,
    beoordeel_boven_onder,
    beoordeel_naden,
    bereid_bolovergangen_voor,
    bereid_bril_export_voor,
    bereid_toegankelijke_versie_voor,
    beschrijf,
    bewaak_bolresolutie,
    bewaar_kijkrichting,
    bewaar_kleine_bestandsversie,
    bol_archiefprofiel,
    bolbeelden_naar_montage,
    bolcamera_uitleesprofiel,
    koppel_ruimtelijk_geluid,
    koppel_standpunten,
    maak_kleine_schermversies,
    markeer_nabije_objecten,
    markeer_statiefafdruk,
    registreer_kijkgedrag,
    stabiliseer_in_bol,
    trek_kleur_gelijk,
    voeg_beeldbol_samen,
)


# ---------------------------------------------------------------------------
# Hulpmiddelen: echte MP4-dozen bouwen (ISO BMFF)
# ---------------------------------------------------------------------------

def doos(naam: str, inhoud: bytes = b"") -> bytes:
    """Een MP4-doos: vier bytes grootte, vier bytes naam, dan de inhoud."""
    return (len(inhoud) + 8).to_bytes(4, "big") + naam.encode("latin-1") + inhoud


def volle_doos(naam: str, inhoud: bytes = b"", versie: int = 0) -> bytes:
    """Een volledige doos: na de naam eerst één byte versie en drie bytes flags."""
    return doos(naam, bytes([versie]) + b"\x00\x00\x00" + inhoud)


def vast1616(waarde: float) -> bytes:
    """Een 16.16 vast-kommagetal (zoals de stand in ``prhd``), signed."""
    return int(round(waarde * 65536)).to_bytes(4, "big", signed=True)


def visuele_doos(naam: str, breedte: int, hoogte: int, kinderen: bytes = b"") -> bytes:
    """Een visuele beeldingdoos met de breedte en hoogte op hun vaste plaats (24/26)."""
    vast = bytearray(78)
    vast[24:26] = breedte.to_bytes(2, "big")
    vast[26:28] = hoogte.to_bytes(2, "big")
    return doos(naam, bytes(vast) + kinderen)


def geluids_doos(naam: str, kanalen: int, kinderen: bytes = b"") -> bytes:
    """Een geluidsdoos met het kanaalaantal op zijn vaste plaats (16)."""
    vast = bytearray(28)
    vast[16:18] = kanalen.to_bytes(2, "big")
    return doos(naam, bytes(vast) + kinderen)


def bouw_mp4(*, projectie: str = "equi", stereo: int | None = 0,
             yaw: float | None = None, spatie: bool = False,
             breedte: int = 3840, hoogte: int = 1920, colr: bool = False,
             gpmd: bool = False) -> bytes:
    """Bouw een klein maar structuurgetrouw MP4-bestand met de bolmetagegevens.

    De dozen worden op dezelfde manier genest als in een echt bestand:
    ``moov/trak/mdia/minf/stbl/stsd`` met daarin het beeldspoor (``avc1`` met ``sv3d``
    en ``st3d``) en het geluidsspoor (``mp4a`` met ``SA3D``). Alleen de velden die de
    functies opzoeken worden gevuld.
    """
    kinderen = []
    if projectie:
        if projectie == "equi":
            projectie_kind = volle_doos("equi", inhoud=bytes(32))
        elif projectie == "cbmp":
            projectie_kind = volle_doos("cbmp", inhoud=bytes(1))
        else:
            projectie_kind = volle_doos("mshp", inhoud=bytes(1))
        prhd = (volle_doos("prhd", inhoud=vast1616(yaw) + vast1616(0.0) + vast1616(0.0))
                if yaw is not None else b"")
        proj = doos("proj", prhd + projectie_kind)
        svhd = volle_doos("svhd", inhoud=b"test\x00")
        kinderen.append(doos("sv3d", svhd + proj))
    if stereo is not None:
        kinderen.append(doos("st3d", volle_doos("sthd", inhoud=bytes([stereo]))))
    if colr:
        kinderen.append(volle_doos("colr", inhoud=b"\x00" * 10))
    video = visuele_doos("avc1", breedte, hoogte, b"".join(kinderen))
    audio_kinderen = doos("SA3D", b"\x00\x00\x00\x00") if spatie else b""
    audio = geluids_doos("mp4a", 4 if spatie else 2, audio_kinderen)
    stsd = volle_doos("stsd", inhoud=(2).to_bytes(4, "big") + video + audio)
    stbl = doos("stbl", stsd)
    minf = doos("minf", stbl)
    mdia = doos("mdia", minf)
    trak = doos("trak", mdia)
    moov = doos("moov", trak)
    ftyp = doos("ftyp", b"isom" + bytes(4) + b"isom")
    staart = doos("free", b"gpmd") if gpmd else b""
    return ftyp + moov + staart


def schrijf(pad: Path, inhoud) -> Path:
    """Schrijf een bestand (maakt de mappen aan die nodig zijn)."""
    pad.parent.mkdir(parents=True, exist_ok=True)
    if isinstance(inhoud, bytes):
        pad.write_bytes(inhoud)
    else:
        pad.write_text(inhoud, encoding="utf-8")
    return pad


class KaartOpzet(unittest.TestCase):
    def setUp(self) -> None:
        self.tmp = tempfile.TemporaryDirectory()
        self.wortel = Path(self.tmp.name)

    def tearDown(self) -> None:
        self.tmp.cleanup()

    # -- kaartbouwers ------------------------------------------------------

    def gestikte_kaart(self, naam: str = "kaart", proxy: bool = False, **opties) -> Path:
        """Een kaart met één gestikte bol (MP4 met bolmetagegevens)."""
        basis = self.wortel / naam
        inhoud = bouw_mp4(**opties)
        schrijf(basis / "bol.mp4", inhoud)
        if proxy:
            schrijf(basis / "proxy" / "bol.mp4", bouw_mp4(breedte=1920, hoogte=960))
        schrijf(basis / "notitie.txt", "bolmateriaal")
        return basis

    def insta360_kaart(self, naam: str = "insta") -> Path:
        """Een kaart met een ongestikt dual-lens-paar van Insta360 (.insv)."""
        basis = self.wortel / naam
        schrijf(basis / "DCIM" / "Camera01" / "VID_20260101_120000_00_001.insv",
                b"insta-006\x00" * 4)
        schrijf(basis / "DCIM" / "Camera01" / "VID_20260101_120000_10_001.insv",
                b"insta-010\x00" * 4)
        return basis

    def lege_map(self, naam: str = "leeg") -> Path:
        """Een map met alleen een nietszeggend bestand: geen bolmateriaal."""
        basis = self.wortel / naam
        schrijf(basis / "notitie.txt", "geen bolmateriaal")
        return basis


# ---------------------------------------------------------------------------
# 801
# ---------------------------------------------------------------------------

class SamenvoegenTest(KaartOpzet):
    def test_dual_lens_paar_wordt_gegroepeerd(self) -> None:
        uit = voeg_beeldbol_samen(self.insta360_kaart())
        self.assertEqual(uit["status"], "gevonden")
        self.assertTrue(uit["reeksen"])
        self.assertIn("vid_20260101_120000", uit["te_stikken"][0])

    def test_al_gestikt_wordt_gemeld(self) -> None:
        uit = voeg_beeldbol_samen(self.gestikte_kaart())
        self.assertTrue(uit["al_bol"])
        self.assertTrue(uit["reden"])

    def test_zonder_materiaal_niet_vast_te_stellen(self) -> None:
        uit = voeg_beeldbol_samen(self.lege_map())
        self.assertEqual(uit["status"], "niet vast te stellen")


# ---------------------------------------------------------------------------
# 802
# ---------------------------------------------------------------------------

class NadenTest(KaartOpzet):
    def test_gestikte_bol_beoordeeld(self) -> None:
        uit = beoordeel_naden(self.gestikte_kaart())
        self.assertEqual(uit["status"], "gevonden")
        self.assertTrue(uit["clips"][0]["gestikt"])

    def test_zonder_materiaal_niet_vast_te_stellen(self) -> None:
        uit = beoordeel_naden(self.lege_map())
        self.assertEqual(uit["status"], "niet vast te stellen")
        self.assertTrue(uit["reden"])


# ---------------------------------------------------------------------------
# 803
# ---------------------------------------------------------------------------

class KijkrichtingTest(KaartOpzet):
    def test_stand_gelezen(self) -> None:
        uit = bewaar_kijkrichting(self.gestikte_kaart(yaw=30.0))
        self.assertEqual(uit["status"], "gevonden")
        self.assertAlmostEqual(uit["clips"][0]["kijkrichting"]["yaw"], 30.0, places=3)

    def test_zonder_stand_niet_vast_te_stellen(self) -> None:
        uit = bewaar_kijkrichting(self.gestikte_kaart(yaw=None))
        self.assertEqual(uit["status"], "niet vast te stellen")
        self.assertTrue(uit["reden"])


# ---------------------------------------------------------------------------
# 804
# ---------------------------------------------------------------------------

class BovenOnderTest(KaartOpzet):
    def test_poolstreken_berekend(self) -> None:
        uit = beoordeel_boven_onder(self.gestikte_kaart())
        self.assertEqual(uit["status"], "gevonden")
        self.assertTrue(uit["clips"][0]["poolstreken"]["boven"])

    def test_zonder_afmetingen_niet_vast_te_stellen(self) -> None:
        uit = beoordeel_boven_onder(self.gestikte_kaart(breedte=0, hoogte=0))
        self.assertEqual(uit["status"], "niet vast te stellen")


# ---------------------------------------------------------------------------
# 805
# ---------------------------------------------------------------------------

class RuimtelijkGeluidTest(KaartOpzet):
    def test_spatial_audio_herkend(self) -> None:
        uit = koppel_ruimtelijk_geluid(self.gestikte_kaart(spatie=True))
        self.assertEqual(uit["status"], "gevonden")
        self.assertTrue(uit["clips"][0]["ruimtelijk_gemeld"])

    def test_gewoon_stereo_niet_vast_te_stellen(self) -> None:
        uit = koppel_ruimtelijk_geluid(self.gestikte_kaart(spatie=False))
        self.assertEqual(uit["status"], "niet vast te stellen")
        self.assertTrue(uit["reden"])


# ---------------------------------------------------------------------------
# 806
# ---------------------------------------------------------------------------

class BrilExportTest(KaartOpzet):
    def test_bol_geschikt_voor_bril(self) -> None:
        uit = bereid_bril_export_voor(self.gestikte_kaart())
        self.assertEqual(uit["status"], "gevonden")
        self.assertTrue(uit["geschikt"])

    def test_zonder_bol_niet_vast_te_stellen(self) -> None:
        uit = bereid_bril_export_voor(self.lege_map())
        self.assertEqual(uit["status"], "niet vast te stellen")


# ---------------------------------------------------------------------------
# 807
# ---------------------------------------------------------------------------

class NabijeObjectenTest(KaartOpzet):
    def test_aandachtsgebieden_aangewezen(self) -> None:
        uit = markeer_nabije_objecten(self.gestikte_kaart())
        self.assertEqual(uit["status"], "gevonden")
        self.assertTrue(uit["clips"][0]["aandachtsgebieden"])

    def test_zonder_materiaal_niet_vast_te_stellen(self) -> None:
        uit = markeer_nabije_objecten(self.lege_map())
        self.assertEqual(uit["status"], "niet vast te stellen")


# ---------------------------------------------------------------------------
# 808
# ---------------------------------------------------------------------------

class StabilisatieTest(KaartOpzet):
    def test_gyrospoor_gevonden(self) -> None:
        uit = stabiliseer_in_bol(self.gestikte_kaart(gpmd=True))
        self.assertEqual(uit["status"], "gevonden")
        self.assertTrue(uit["met_sensor_spoor"])

    def test_zonder_spoor_niet_vast_te_stellen(self) -> None:
        uit = stabiliseer_in_bol(self.lege_map())
        self.assertEqual(uit["status"], "niet vast te stellen")


# ---------------------------------------------------------------------------
# 809
# ---------------------------------------------------------------------------

class StatiefTest(KaartOpzet):
    def test_onderste_strook_aangewezen(self) -> None:
        uit = markeer_statiefafdruk(self.gestikte_kaart())
        self.assertEqual(uit["status"], "gevonden")
        self.assertTrue(uit["clips"][0]["onderkant"])

    def test_zonder_afmetingen_niet_vast_te_stellen(self) -> None:
        uit = markeer_statiefafdruk(self.gestikte_kaart(breedte=0, hoogte=0))
        self.assertEqual(uit["status"], "niet vast te stellen")


# ---------------------------------------------------------------------------
# 810
# ---------------------------------------------------------------------------

class SchermversiesTest(KaartOpzet):
    def test_uitsnede_berekend(self) -> None:
        uit = maak_kleine_schermversies(self.gestikte_kaart(), fov_graden=90.0)
        self.assertEqual(uit["status"], "gevonden")
        self.assertEqual(uit["clips"][0]["uitsnede"]["breedte"], round(3840 / 4))

    def test_zonder_materiaal_niet_vast_te_stellen(self) -> None:
        uit = maak_kleine_schermversies(self.lege_map())
        self.assertEqual(uit["status"], "niet vast te stellen")


# ---------------------------------------------------------------------------
# 811
# ---------------------------------------------------------------------------

class KleurTest(KaartOpzet):
    def test_kleurinformatie_gemeld(self) -> None:
        uit = trek_kleur_gelijk(self.gestikte_kaart(colr=True))
        self.assertEqual(uit["status"], "gevonden")
        self.assertTrue(uit["clips"][0]["kleurinformatie"])

    def test_zonder_materiaal_niet_vast_te_stellen(self) -> None:
        uit = trek_kleur_gelijk(self.lege_map())
        self.assertEqual(uit["status"], "niet vast te stellen")


# ---------------------------------------------------------------------------
# 812
# ---------------------------------------------------------------------------

class KijkgedragTest(KaartOpzet):
    def test_metingen_worden_bewaard(self) -> None:
        uit = registreer_kijkgedrag(self.gestikte_kaart(),
                                    {"bol.mp4": [[20, 0], [30, 5]]})
        self.assertEqual(uit["status"], "gevonden")
        self.assertTrue(uit["clips"][0]["metingen"])

    def test_zonder_metingen_niet_vast_te_stellen(self) -> None:
        uit = registreer_kijkgedrag(self.gestikte_kaart())
        self.assertEqual(uit["status"], "niet vast te stellen")
        self.assertTrue(uit["reden"])


# ---------------------------------------------------------------------------
# 813
# ---------------------------------------------------------------------------

class ResolutieTest(KaartOpzet):
    def test_pixels_per_graad_en_eis(self) -> None:
        uit = bewaak_bolresolutie(self.gestikte_kaart(), vereiste_per_graad=8)
        self.assertEqual(uit["status"], "gevonden")
        self.assertTrue(uit["clips"][0]["voldoet_aan_eis"])
        self.assertIn("bol.mp4", uit["voldoet"])

    def test_zonder_eis_niet_vast_te_stellen(self) -> None:
        uit = bewaak_bolresolutie(self.gestikte_kaart())
        self.assertEqual(uit["status"], "gevonden")
        self.assertIsNone(uit["voldoet"])
        self.assertTrue(uit["reden"])

    def test_zonder_afmetingen_niet_vast_te_stellen(self) -> None:
        uit = bewaak_bolresolutie(self.gestikte_kaart(breedte=0, hoogte=0))
        self.assertEqual(uit["status"], "niet vast te stellen")


# ---------------------------------------------------------------------------
# 814
# ---------------------------------------------------------------------------

class OvergangenTest(KaartOpzet):
    def test_paren_gevormd(self) -> None:
        basis = self.gestikte_kaart("reeks")
        schrijf(basis / "bol2.mp4", bouw_mp4(yaw=45.0))
        uit = bereid_bolovergangen_voor(basis)
        self.assertEqual(uit["status"], "gevonden")
        self.assertTrue(uit["overgangen"])

    def test_zonder_opnames_niet_vast_te_stellen(self) -> None:
        uit = bereid_bolovergangen_voor(self.lege_map())
        self.assertEqual(uit["status"], "niet vast te stellen")


# ---------------------------------------------------------------------------
# 815
# ---------------------------------------------------------------------------

class StandpuntenTest(KaartOpzet):
    def test_standpunten_gekoppeld(self) -> None:
        basis = self.gestikte_kaart("tour", yaw=10.0)
        schrijf(basis / "bol2.mp4", bouw_mp4(yaw=90.0))
        uit = koppel_standpunten(basis)
        self.assertEqual(uit["status"], "gevonden")
        self.assertTrue(uit["rondleiding"])

    def test_zonder_materiaal_niet_vast_te_stellen(self) -> None:
        uit = koppel_standpunten(self.lege_map())
        self.assertEqual(uit["status"], "niet vast te stellen")


# ---------------------------------------------------------------------------
# 816
# ---------------------------------------------------------------------------

class UitleesprofielTest(KaartOpzet):
    def test_profiel_uit_de_kaart(self) -> None:
        uit = bolcamera_uitleesprofiel(self.insta360_kaart())
        self.assertEqual(uit["status"], "gevonden")
        self.assertTrue(uit["twee_lenzen"])

    def test_profiel_uit_het_model(self) -> None:
        uit = bolcamera_uitleesprofiel(model="Insta360 X3")
        self.assertEqual(uit["status"], "gevonden")
        self.assertTrue(uit["twee_lenzen"])

    def test_onbekend_model_zonder_kaart_niet_vast_te_stellen(self) -> None:
        uit = bolcamera_uitleesprofiel(model="onbekend-x")
        self.assertEqual(uit["status"], "niet vast te stellen")


# ---------------------------------------------------------------------------
# 817
# ---------------------------------------------------------------------------

class MontageTest(KaartOpzet):
    def test_stappen_per_programma(self) -> None:
        uit = bolbeelden_naar_montage(self.gestikte_kaart(), "resolve")
        self.assertEqual(uit["status"], "gevonden")
        self.assertIn("Media Pool", " ".join(uit["stappen"]))

    def test_zonder_media_niet_vast_te_stellen(self) -> None:
        uit = bolbeelden_naar_montage(self.lege_map(), "resolve")
        self.assertEqual(uit["status"], "niet vast te stellen")


# ---------------------------------------------------------------------------
# 818
# ---------------------------------------------------------------------------

class KleineBestandenTest(KaartOpzet):
    def test_proxy_gekoppeld(self) -> None:
        uit = bewaar_kleine_bestandsversie(self.gestikte_kaart(proxy=True))
        self.assertEqual(uit["status"], "gevonden")
        self.assertTrue(uit["koppels"])

    def test_zonder_proxy_niet_vast_te_stellen(self) -> None:
        uit = bewaar_kleine_bestandsversie(self.gestikte_kaart())
        self.assertEqual(uit["status"], "niet vast te stellen")
        self.assertTrue(uit["reden"])


# ---------------------------------------------------------------------------
# 819
# ---------------------------------------------------------------------------

class ArchiefTest(KaartOpzet):
    def test_archiefprofiel_met_termijn(self) -> None:
        uit = bol_archiefprofiel(self.gestikte_kaart(), "10 jaar")
        self.assertEqual(uit["status"], "gevonden")
        self.assertEqual(uit["bewaartermijn"], "10 jaar")
        self.assertTrue(uit["projecties"])

    def test_zonder_termijn_niet_vast_te_stellen(self) -> None:
        uit = bol_archiefprofiel(self.gestikte_kaart())
        self.assertIsNone(uit["bewaartermijn"])
        self.assertTrue(uit["reden"])

    def test_zonder_materiaal_niet_vast_te_stellen(self) -> None:
        leeg = self.wortel / "echt-leeg"
        leeg.mkdir()
        uit = bol_archiefprofiel(leeg)
        self.assertEqual(uit["status"], "niet vast te stellen")


# ---------------------------------------------------------------------------
# 820
# ---------------------------------------------------------------------------

class ToegankelijkheidTest(KaartOpzet):
    def test_vlakke_versie_berekend(self) -> None:
        uit = bereid_toegankelijke_versie_voor(self.gestikte_kaart())
        self.assertEqual(uit["status"], "gevonden")
        self.assertTrue(uit["clips"][0]["vlakke_versie"])

    def test_zonder_materiaal_niet_vast_te_stellen(self) -> None:
        uit = bereid_toegankelijke_versie_voor(self.lege_map())
        self.assertEqual(uit["status"], "niet vast te stellen")


# ---------------------------------------------------------------------------
# De optietabel en de constanten
# ---------------------------------------------------------------------------

class OptietabelTest(unittest.TestCase):
    def test_twintig_opties_801_tot_820(self) -> None:
        self.assertEqual(len(OPTIES), 20)
        self.assertEqual([rij[0] for rij in OPTIES], list(range(801, 821)))

    def test_elke_functie_is_een_echte_functie(self) -> None:
        for _nummer, _titel, functie in OPTIES:
            self.assertTrue(callable(getattr(ecosysteem_360, functie)),
                            f"{functie} is geen echte functie")

    def test_beschrijf_noemt_alles(self) -> None:
        tekst = beschrijf()
        for _nummer, _titel, functie in OPTIES:
            self.assertIn(functie, tekst)
        self.assertIn("Nog na te gaan", tekst)

    def test_formaten_hebben_iets_om_aan_te_herkennen(self) -> None:
        for formaat in BOL_FORMATEN:
            self.assertTrue(formaat["naam"])
            self.assertTrue(formaat["extensies"] or formaat["mappen"])

    def test_nog_na_te_gaan_heeft_altijd_een_reden(self) -> None:
        for punt in NOG_NA_TE_GAAN:
            self.assertTrue(punt["onderwerp"])
            self.assertTrue(punt["waarom"])


if __name__ == "__main__":
    unittest.main()
