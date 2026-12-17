"""Tests voor het drone- en luchtopname-ecosysteem (500-boek 781-800).

Er wordt met een nagebouwde dronekaart in een tijdelijk mapje gewerkt: nepgemaakte
``.MP4``-bestanden met een videomonsterbeschrijving waaruit de resolutie te lezen is, en
``.SRT``-telemetriebestanden in het gangbare DJI-formaat met tijdstip, GPS, hoogte en
brandpuntsafstand. Zo wordt bewezen dat elke functie echt in het bestand, de kop of de
telemetrie kijkt, de hoogte en snelheid narekent en niets gokt.
"""
from __future__ import annotations

import tempfile
import unittest
from datetime import datetime, timedelta
from pathlib import Path

from inname import ecosysteem_drone as dr
from inname.ecosysteem_drone import (
    NOG_NA_TE_GAAN,
    OPTIES,
    DroneFout,
    archiefprofiel,
    beweging_markeren,
    hoogte_snelheid_lezen,
    klantafstemming,
    kleurcorrectie_lucht,
    lensgegevens,
    lensvervorming_voorbereiden,
    naar_montage,
    per_batterij_scheiden,
    per_hoogte_groeperen,
    resolutie_bewaken,
    snel_hoogtepunt,
    stabiele_overgangen,
    stabilisatie_markeren,
    toestemming_vastleggen,
    uitleesprofiel,
    vluchtgebied_noteren,
    vluchtgegevens_koppelen,
    vluchtlogboek_bewaren,
    windinvloed_markeren,
)


def maak_video_bytes(breedte: int = 3840, hoogte: int = 2160, fourcc: bytes = b"avc1") -> bytes:
    """Een nagebouwd MP4/MOV-fragment met een leesbare videomonsterbeschrijving.

    De box begint met de grootte en de fourcc; de breedte en hoogte staan op hun vaste
    plek in de ``VisualSampleEntry`` (offset 32/34 vanaf de boxgrootte).
    """
    kop = b"\x00\x00\x00\x50" + b"ftypmp42" + b"\x00" * 8
    box = (b"\x00\x00\x00\x40" + fourcc + b"\x00" * 24
           + breedte.to_bytes(2, "big") + hoogte.to_bytes(2, "big"))
    return kop + box + b"\x00" * 64


def maak_srt(monsters: list[dict]) -> str:
    """Bouw een SRT-telemetriebestand in het gangbare DJI-formaat."""
    regels = []
    for nummer, m in enumerate(monsters, start=1):
        t = m["tijd"]
        stempel = (f"{t.year:04d}-{t.month:02d}-{t.day:02d} "
                   f"{t.hour:02d}:{t.minute:02d}:{t.second:02d}.{t.microsecond // 1000:03d}")
        velden = [
            f"[iso: {int(m.get('iso', 100))}]",
            "[shutter: 1/120.0]",
            f"[fnum: {m.get('fnum', 2.8)}]",
        ]
        if "focal_len" in m:
            velden.append(f"[focal_len: {m['focal_len']:.2f}]")
        velden.append(f"[latitude: {m['latitude']:.5f}]")
        velden.append(f"[longitude: {m['longitude']:.5f}]")
        velden.append(f"[rel_alt: {m['rel_alt']:.3f} abs_alt: {m['abs_alt']:.3f}]")
        blok = (f"{nummer}\n00:00:00,000 --> 00:00:00,033\n"
                f'<font size="36">FrameCnt: {nummer}, DiffTime: 33ms\n'
                f"{stempel}\n{' '.join(velden)}</font>")
        regels.append(blok)
    return "\n\n".join(regels) + "\n"


def standaard_monsters(begin: datetime | None = None) -> list[dict]:
    """Vijf telemetriepunten die met ongeveer 11 m/s noordwaarts bewegen."""
    if begin is None:
        begin = datetime(2022, 5, 15, 12, 0, 0)
    hoogtes = [30.0, 50.0, 65.0, 80.0, 100.0]
    return [
        {"tijd": begin + timedelta(seconds=i), "latitude": 52.0 + i * 0.0001,
         "longitude": 4.0, "rel_alt": ra, "abs_alt": ra + 15.0,
         "focal_len": 24.0, "iso": 100, "fnum": 2.8}
        for i, ra in enumerate(hoogtes)
    ]


def maak_kaartmap(met_video: bool = True, met_srt: bool = True, met_thm: bool = True,
                  met_proxy: bool = False, breedte: int = 3840, hoogte: int = 2160,
                  twee_vluchten: bool = False) -> Path:
    """Bouw een nagebouwde dronekaart in een tijdelijk mapje."""
    basis = Path(tempfile.mkdtemp())
    dcim = basis / "DCIM" / "100MEDIA"
    dcim.mkdir(parents=True)
    stam = "DJI_20220515120000_0001_D"
    if met_video:
        (dcim / f"{stam}.MP4").write_bytes(maak_video_bytes(breedte, hoogte))
    if met_srt:
        (dcim / f"{stam}.SRT").write_text(maak_srt(standaard_monsters()), encoding="utf-8")
    if met_thm:
        (dcim / f"{stam}.THM").write_bytes(b"\xff\xd8\xff" + b"\x00" * 32)
    if met_proxy:
        (dcim / f"{stam}.LRF").write_bytes(b"\x00" * 128)
    if twee_vluchten:
        stam2 = "DJI_20220515123000_0001_D"
        if met_video:
            (dcim / f"{stam2}.MP4").write_bytes(maak_video_bytes(breedte, hoogte))
        if met_srt:
            (dcim / f"{stam2}.SRT").write_text(
                maak_srt(standaard_monsters(datetime(2022, 5, 15, 12, 30, 0))),
                encoding="utf-8")
    return basis


class VluchtgegevensKoppelenTest(unittest.TestCase):
    def test_koppelt_tijd_en_locatie(self) -> None:
        uit = vluchtgegevens_koppelen(maak_kaartmap())
        self.assertEqual(uit["status"], "gekoppeld")
        clip = uit["clips"][0]
        self.assertEqual(clip["opnametijd"], "2022-05-15 12:00:00")
        self.assertAlmostEqual(clip["latitude"], 52.0, places=3)

    def test_lege_map_is_lege_status(self) -> None:
        uit = vluchtgegevens_koppelen(Path(tempfile.mkdtemp()))
        self.assertEqual(uit["status"], "leeg")

    def test_niet_bestaande_map_faalt_met_uitleg(self) -> None:
        with self.assertRaises(DroneFout):
            vluchtgegevens_koppelen("/bestaat/niet/xyz")


class BewegingMarkerenTest(unittest.TestCase):
    def test_markeert_snelle_beweging(self) -> None:
        uit = beweging_markeren(maak_kaartmap())
        self.assertEqual(uit["status"], "gemarkeerd")
        self.assertGreater(uit["clips"][0]["snelheid_max_m_s"], 8.0)

    def test_zonder_telemetrie_onbekend(self) -> None:
        uit = beweging_markeren(maak_kaartmap(met_srt=False))
        self.assertEqual(uit["status"], "onbekend")


class VluchtlogboekBewarenTest(unittest.TestCase):
    def test_schrijft_een_logboek(self) -> None:
        doel = Path(tempfile.mkdtemp()) / "vluchtlogboek.csv"
        uit = vluchtlogboek_bewaren(maak_kaartmap(), opslaan_pad=doel)
        self.assertEqual(uit["status"], "bewaard")
        self.assertTrue(doel.is_file())
        self.assertIn("hoogte_max_m", doel.read_text(encoding="utf-8"))

    def test_lege_map_is_lege_status(self) -> None:
        uit = vluchtlogboek_bewaren(Path(tempfile.mkdtemp()))
        self.assertEqual(uit["status"], "leeg")


class PerBatterijScheidenTest(unittest.TestCase):
    def test_scheidt_twee_vluchten_op_het_tijdsgat(self) -> None:
        uit = per_batterij_scheiden(maak_kaartmap(twee_vluchten=True))
        self.assertEqual(uit["status"], "gescheiden")
        self.assertEqual(uit["aantal_groepen"], 2)

    def test_een_clip_geeft_een_groep(self) -> None:
        uit = per_batterij_scheiden(maak_kaartmap())
        self.assertEqual(uit["aantal_groepen"], 1)

    def test_zonder_tijdstip_wordt_gemeld(self) -> None:
        basis = Path(tempfile.mkdtemp())
        (basis / "clip_zonder_stempel.mp4").write_bytes(maak_video_bytes())
        uit = per_batterij_scheiden(basis)
        self.assertEqual(uit["status"], "onbekend")
        self.assertIn("clip_zonder_stempel.mp4", uit["zonder_tijdstip"])


class PerHoogteGroeperenTest(unittest.TestCase):
    def test_groepeert_op_hoogteklasse(self) -> None:
        uit = per_hoogte_groeperen(maak_kaartmap(), stap_m=10.0)
        self.assertEqual(uit["status"], "gegroepeerd")
        self.assertTrue(uit["klassen"])

    def test_zonder_hoogte_onbekend(self) -> None:
        uit = per_hoogte_groeperen(maak_kaartmap(met_srt=False))
        self.assertEqual(uit["status"], "onbekend")
        self.assertTrue(uit["zonder_hoogte"])


class LensvervormingVoorbereidenTest(unittest.TestCase):
    def test_met_profiel_geeft_een_recept(self) -> None:
        uit = lensvervorming_voorbereiden(
            maak_kaartmap(), profiel={"naam": "droneprofiel", "coefficienten": [0.1, -0.05]})
        self.assertEqual(uit["status"], "recept")
        self.assertTrue(uit["stappen"])

    def test_zonder_profiel_meldt_dat_het_ontbreekt(self) -> None:
        uit = lensvervorming_voorbereiden(maak_kaartmap())
        self.assertEqual(uit["status"], "onbekend")
        self.assertIn("vervormingsco", uit["reden"])

    def test_zonder_telemetrie_geen_brandpunt(self) -> None:
        uit = lensvervorming_voorbereiden(maak_kaartmap(met_srt=False))
        self.assertIsNone(uit["brandpuntsafstand_mm"])


class KleurcorrectieLuchtTest(unittest.TestCase):
    def test_geeft_een_recept_voor_de_kaart(self) -> None:
        uit = kleurcorrectie_lucht(maak_kaartmap())
        self.assertEqual(uit["status"], "recept")
        self.assertTrue(uit["clips"])

    def test_lege_lijst_is_leeg(self) -> None:
        uit = kleurcorrectie_lucht([])
        self.assertEqual(uit["status"], "leeg")


class VluchtgebiedNoterenTest(unittest.TestCase):
    def test_bepaalt_het_gebied_uit_gps(self) -> None:
        uit = vluchtgebied_noteren(maak_kaartmap())
        self.assertEqual(uit["status"], "vastgelegd")
        self.assertGreaterEqual(uit["gebied"]["noord"], uit["gebied"]["zuid"])
        self.assertEqual(uit["gebied"]["aantal_punten"], 5)

    def test_zonder_gps_onbekend(self) -> None:
        uit = vluchtgebied_noteren(maak_kaartmap(met_srt=False))
        self.assertEqual(uit["status"], "onbekend")


class ToestemmingVastleggenTest(unittest.TestCase):
    def test_legt_een_vergunning_vast(self) -> None:
        uit = toestemming_vastleggen({"project": "Luchtshow", "vergunningen": ["G-123"]})
        self.assertEqual(uit["status"], "vastgelegd")
        self.assertEqual(uit["vergunningen"], ["G-123"])

    def test_schrijft_weg_naar_het_pad(self) -> None:
        doel = Path(tempfile.mkdtemp()) / "toestemming.json"
        uit = toestemming_vastleggen({"vergunningen": ["G-9"]}, opslaan_pad=doel)
        self.assertEqual(uit["status"], "vastgelegd")
        self.assertTrue(doel.is_file())

    def test_zonder_gegevens_onbekend(self) -> None:
        uit = toestemming_vastleggen(None)
        self.assertEqual(uit["status"], "onbekend")


class SnelHoogtepuntTest(unittest.TestCase):
    def test_kiest_een_clip(self) -> None:
        uit = snel_hoogtepunt(maak_kaartmap(), doel_seconden=4.0)
        self.assertEqual(uit["status"], "gekozen")
        self.assertTrue(uit["keuze"])

    def test_zonder_telemetrie_onbekend(self) -> None:
        uit = snel_hoogtepunt(maak_kaartmap(met_srt=False))
        self.assertEqual(uit["status"], "onbekend")


class StabieleOvergangenTest(unittest.TestCase):
    def test_berekent_overgangsvensters(self) -> None:
        uit = stabiele_overgangen([{"naam": "clip1", "duur_s": 20.0}],
                                  overgang_seconden=1.5)
        self.assertEqual(uit["status"], "voorbereid")
        self.assertEqual(uit["overgangen"][0]["begin_venster"], [0.0, 1.5])

    def test_lege_lijst_is_leeg(self) -> None:
        uit = stabiele_overgangen([])
        self.assertEqual(uit["status"], "leeg")


class StabilisatieMarkerenTest(unittest.TestCase):
    def test_markeert_uit_de_hand(self) -> None:
        uit = stabilisatie_markeren(maak_kaartmap(met_srt=False), uit_hand=True)
        self.assertEqual(uit["status"], "gemarkeerd")
        self.assertTrue(uit["clips"][0]["markeer"])

    def test_zonder_aanwijzing_geen_markering(self) -> None:
        uit = stabilisatie_markeren(maak_kaartmap(met_srt=False))
        self.assertEqual(uit["status"], "geen")


class HoogteSnelheidLezenTest(unittest.TestCase):
    def test_leest_hoogte_en_snelheid(self) -> None:
        uit = hoogte_snelheid_lezen(maak_kaartmap())
        self.assertEqual(uit["status"], "gelezen")
        self.assertEqual(uit["clips"][0]["hoogte_rel_max_m"], 100.0)
        self.assertGreater(uit["clips"][0]["snelheid_max_m_s"], 0.0)

    def test_zonder_telemetrie_onbekend(self) -> None:
        uit = hoogte_snelheid_lezen(maak_kaartmap(met_srt=False))
        self.assertEqual(uit["status"], "onbekend")


class ResolutieBewakenTest(unittest.TestCase):
    def test_meet_de_resolutie_uit_het_bestand(self) -> None:
        uit = resolutie_bewaken(maak_kaartmap(), doel_breedte=1920, doel_hoogte=1080)
        self.assertEqual(uit["status"], "gemeten")
        self.assertEqual(uit["clips"][0]["breedte"], 3840)
        self.assertTrue(uit["clips"][0]["voldoet"])

    def test_te_lage_resolutie_wordt_gemeld(self) -> None:
        uit = resolutie_bewaken(maak_kaartmap(breedte=1280, hoogte=720),
                                doel_breedte=3840)
        self.assertIn(uit["clips"][0]["naam"], uit["tekort"])

    def test_zonder_monsterbeschrijving_onbekend(self) -> None:
        basis = Path(tempfile.mkdtemp())
        (basis / "kapot.mp4").write_bytes(b"geen monsterbeschrijving hier" + b"\x00" * 40)
        uit = resolutie_bewaken(basis)
        self.assertEqual(uit["status"], "onbekend")

    def test_lege_map_onbekend(self) -> None:
        uit = resolutie_bewaken(Path(tempfile.mkdtemp()))
        self.assertEqual(uit["status"], "onbekend")


class LensgegevensTest(unittest.TestCase):
    def test_leest_de_brandpuntsafstand(self) -> None:
        uit = lensgegevens(maak_kaartmap())
        self.assertEqual(uit["status"], "gelezen")
        self.assertEqual(uit["clips"][0]["brandpuntsafstand_mm"], [24.0])

    def test_zonder_telemetrie_onbekend(self) -> None:
        uit = lensgegevens(maak_kaartmap(met_srt=False))
        self.assertEqual(uit["status"], "onbekend")


class WindinvloedMarkerenTest(unittest.TestCase):
    def test_aangeleverde_wind_boven_de_drempel(self) -> None:
        uit = windinvloed_markeren(maak_kaartmap(met_srt=False), wind_m_s=12.0)
        self.assertEqual(uit["status"], "gemarkeerd")
        self.assertTrue(uit["wind_aangeleverd"])

    def test_zonder_aanwijzing_geen_markering(self) -> None:
        uit = windinvloed_markeren(maak_kaartmap(met_srt=False))
        self.assertEqual(uit["status"], "geen")


class UitleesprofielTest(unittest.TestCase):
    def test_geeft_het_profiel_van_een_bekend_model(self) -> None:
        uit = uitleesprofiel("DJI Mavic-serie")
        self.assertEqual(uit["status"], "gevonden")
        self.assertIn(".SRT", uit["bestandsvormen"])

    def test_onbekend_model_geeft_veilig_advies(self) -> None:
        uit = uitleesprofiel("Onbekend Model X")
        self.assertEqual(uit["status"], "onbekend")
        self.assertIn("hele kaart", uit["advies"][0])


class NaarMontageTest(unittest.TestCase):
    def test_schrijft_een_aanhaaklijst(self) -> None:
        doel = Path(tempfile.mkdtemp()) / "montage.csv"
        uit = naar_montage(maak_kaartmap(), doel_pad=doel)
        self.assertEqual(uit["status"], "geschreven")
        self.assertIn("DJI_20220515120000_0001_D.MP4", doel.read_text(encoding="utf-8"))

    def test_zonder_bestanden_is_de_lijst_leeg(self) -> None:
        uit = naar_montage([], doel_pad=Path(tempfile.mkdtemp()) / "leeg.csv")
        self.assertEqual(uit["status"], "leeg")


class ArchiefprofielTest(unittest.TestCase):
    def test_rekent_de_bewaar_termijn_uit(self) -> None:
        uit = archiefprofiel("Documentaire X", opname_datum="2024-06-01",
                             bewaartermijn_jaren=5)
        self.assertEqual(uit["bewaren_tot"], "2029-06-01")

    def test_ongeldige_datum_faalt_met_uitleg(self) -> None:
        with self.assertRaises(DroneFout):
            archiefprofiel("X", opname_datum="geen-datum")


class KlantafstemmingTest(unittest.TestCase):
    def test_meldt_wat_ontbreekt(self) -> None:
        uit = klantafstemming(["kustlijn", "haven"], aangeleverd=["kustlijn"])
        self.assertEqual(uit["status"], "open")
        self.assertEqual(uit["ontbreekt"], ["haven"])

    def test_niets_ontbreekt_is_rond(self) -> None:
        uit = klantafstemming(["kustlijn"], aangeleverd=["kustlijn"])
        self.assertEqual(uit["status"], "rond")

    def test_zonder_wensen_is_leeg(self) -> None:
        uit = klantafstemming([])
        self.assertEqual(uit["status"], "leeg")


class BoekhoudingTest(unittest.TestCase):
    def test_alle_twintig_opties_hebben_een_functie(self) -> None:
        self.assertEqual(len(OPTIES), 20)
        self.assertEqual([n for n, _, _ in OPTIES], list(range(781, 801)))
        for _, _, functie in OPTIES:
            self.assertTrue(callable(getattr(dr, functie)), functie)

    def test_nog_na_te_gaan_noemt_de_reden(self) -> None:
        self.assertTrue(NOG_NA_TE_GAAN)
        for punt in NOG_NA_TE_GAAN:
            self.assertTrue(punt["onderwerp"])
            self.assertTrue(punt["waarom"])

    def test_beschrijf_bevat_alle_namen(self) -> None:
        tekst = dr.beschrijf()
        for _, _, functie in OPTIES:
            self.assertIn(functie, tekst)


if __name__ == "__main__":  # pragma: no cover
    unittest.main()
