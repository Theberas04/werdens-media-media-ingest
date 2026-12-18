"""Tests voor groep EP (3000-boek 2861-2880): materiaal van derden.

Deze tests werken waar het kan op echte tijdelijke bestanden (``tempfile``), zodat de
controlesommen, de leesbaarheid en het logboek echt worden uitgeoefend en niet op
namaak. Elke optie heeft een eigen test; daarnaast zijn er tests voor de optietabel en
voor de punten die de software niet zelf kan vaststellen.
"""
from __future__ import annotations

import json
import tempfile
import unittest
from pathlib import Path

from applicatie import materiaal_derden as md


# ---------------------------------------------------------------------------
# Hulpmiddelen voor de tests: echte, kleine leveringen maken
# ---------------------------------------------------------------------------

def _maak_kaart(tmp: str, naam: str = "kaart") -> Path:
    """Een eenvoudige Sony-achtige kaart die de herkenning met zekerheid herkent."""
    bron = Path(tmp) / naam
    (bron / "private" / "m4root" / "clip").mkdir(parents=True)
    (bron / "private" / "m4root" / "clip" / "clip0001.mp4").write_bytes(
        b"\x00\x00\x00\x18ftypisom\x00\x00\x00\x00isomavc1" + b"\x00" * 32)
    (bron / "private" / "m4root" / "clip" / "clip0001.xml").write_text(
        "<xml>clip</xml>", encoding="utf-8")
    return bron


def _maak_onbekende_kaart(tmp: str) -> Path:
    """Een map met onbekende bestanden zodat de herkenning niets met zekerheid vindt."""
    bron = Path(tmp) / "onbekend"
    (bron / "raw").mkdir(parents=True)
    (bron / "raw" / "beest.zzz").write_bytes(b"onbekende kop" + b"\x01" * 20)
    (bron / "raw" / "beest2.qqq").write_bytes(b"ook onbekend" + b"\x02" * 10)
    return bron


# ---------------------------------------------------------------------------
# Per optie één test
# ---------------------------------------------------------------------------

class MateriaalVanDerdenInnemenTest(unittest.TestCase):
    """2861 — innemen met dezelfde controles als eigen materiaal."""

    def test_neemt_map_in_en_berekent_controlesommen(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            kaart = _maak_kaart(tmp)
            uit = md.materiaal_van_derden_innemen(kaart, leverancier="Studio X")
            self.assertEqual(uit["nummer"], 2861)
            self.assertEqual(uit["status"], "klaar_voor_inname")
            self.assertEqual(uit["aantal_bestanden"], 2)
            self.assertEqual(len(uit["controlesommen"]), 2)

    def test_weigert_een_map_zonder_bestanden(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            leeg = Path(tmp) / "leeg"
            leeg.mkdir()
            self.assertEqual(md.materiaal_van_derden_innemen(leeg, leverancier="X")["status"],
                             "geweigerd")


class ExterneLeveringRegistrerenTest(unittest.TestCase):
    """2862 — wie, wat, wanneer en met welke afspraken."""

    def test_registreert_een_complete_levering(self) -> None:
        uit = md.externe_levering_registreren(leverancier="Freelancer A", bron="/schijf/1",
                                              ontvangen="2026-12-18T08:00:00+01:00",
                                              afspraken="twee kaarten, ProRes")
        self.assertEqual(uit["status"], "geregistreerd")
        self.assertEqual(uit["registratie"]["leverancier"], "Freelancer A")

    def test_meldt_ontbrekende_gegevens(self) -> None:
        uit = md.externe_levering_registreren(leverancier="", bron="", ontvangen="")
        self.assertEqual(uit["status"], "onvolledig")
        self.assertIn("leverancier", uit["reden"])


class KaartVanAnderBedrijfTest(unittest.TestCase):
    """2863 — herkent de structuur zonder gepuzzel."""

    def test_herkent_een_bekende_kaart(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            uit = md.kaart_van_ander_bedrijf_lezen(_maak_kaart(tmp))
            self.assertEqual(uit["status"], "herkend")
            self.assertTrue(uit["structuur"])
            self.assertTrue(uit["advies"])

    def test_onbekende_kaart_krijgt_veilig_advies(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            uit = md.kaart_van_ander_bedrijf_lezen(_maak_onbekende_kaart(tmp))
            self.assertEqual(uit["status"], "onbekend")
            self.assertTrue(uit["advies"])


class DroneleverancierMateriaalTest(unittest.TestCase):
    """2864 — afwijkende mappen en bestandsnamen van een droneleverancier."""

    def test_herkent_drone_naamgeving_en_mappen(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            bron = Path(tmp) / "drone"
            (bron / "DCIM" / "100MEDIA").mkdir(parents=True)
            (bron / "DCIM" / "100MEDIA" / "DJI_0001.MP4").write_bytes(b"video")
            (bron / "MISC").mkdir()
            uit = md.droneleverancier_materiaal_innemen(bron)
            self.assertEqual(uit["status"], "herkend")
            self.assertIn("DJI_0001.MP4", uit["naamgeving"])
            self.assertIn("dcim", uit["mappen"])

    def test_onbekende_levering_wordt_gemeld(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            bron = Path(tmp) / "geen"
            bron.mkdir()
            (bron / "iets.dat").write_bytes(b"x")
            self.assertEqual(md.droneleverancier_materiaal_innemen(bron)["status"], "onbekend")


class MateriaalUitBuitenlandTest(unittest.TestCase):
    """2865 — tijdzone, naamgeving en bestandssysteem van het buitenland."""

    def test_waarschuwt_zonder_tijdzone_en_bij_vreemde_namen(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            bron = Path(tmp) / "buitenland"
            bron.mkdir()
            (bron / "opname café.mov").write_bytes(b"x")
            uit = md.materiaal_uit_buitenland_verwerken(bron)
            self.assertEqual(uit["status"], "let_op")
            self.assertTrue(uit["waarschuwingen"])

    def test_herkent_een_tijdzone(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            bron = Path(tmp) / "net"
            bron.mkdir()
            (bron / "clip.mov").write_bytes(b"x")
            uit = md.materiaal_uit_buitenland_verwerken(bron, tijdzone="+02:00")
            self.assertEqual(uit["status"], "volgens_verwachting")
            self.assertIn("tijdzone +02:00 herkend", uit["bewijs"])


class OnbekendeCameraTest(unittest.TestCase):
    """2866 — de mapstructuur zelf afleiden als de camera onbekend is."""

    def test_leidt_structuur_af_bij_onbekende_camera(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            uit = md.onbekende_camera_behandelen(_maak_onbekende_kaart(tmp))
            self.assertEqual(uit["status"], "afgeleid")
            self.assertEqual(uit["afgeleide_mappen"], ["raw"])
            self.assertIn(".zzz", uit["afgeleide_extensies"])

    def test_bekende_camera_hoeft_niets_af_te_leiden(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            uit = md.onbekende_camera_behandelen(_maak_kaart(tmp))
            self.assertEqual(uit["status"], "herkend")
            self.assertEqual(uit["afgeleide_mappen"], [])


class ExterneHardeSchijfTest(unittest.TestCase):
    """2867 — innemen met bewijs dat de schijf onaangeroerd blijft."""

    def test_schijf_blijft_ongewijzigd(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            schijf = _maak_kaart(tmp, "schijf")
            voor = md.hashes_van_bron(schijf)
            uit = md.externe_harde_schijf_innemen(schijf, schijf_id="SSD-01")
            self.assertEqual(uit["status"], "ingenomen")
            self.assertEqual(uit["verklaring"]["status"], "intact")
            # De schijf is na inname nog precies hetzelfde: de sommen komen overeen.
            self.assertEqual(voor, md.hashes_van_bron(schijf))


class UsbStickVerwerkenTest(unittest.TestCase):
    """2868 — aparte controle omdat sticks vaker onvolledig zijn."""

    def test_meldt_lege_bestanden(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            stick = Path(tmp) / "stick"
            stick.mkdir()
            (stick / "goed.mov").write_bytes(b"beeld")
            (stick / "leeg.mov").write_bytes(b"")
            uit = md.usb_stick_verwerken(stick)
            self.assertEqual(uit["status"], "waarschuwing")
            self.assertEqual(uit["leeg"], ["leeg.mov"])

    def test_nette_stick_is_in_orde(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            stick = Path(tmp) / "stick"
            stick.mkdir()
            (stick / "a.mov").write_bytes(b"beeld")
            self.assertEqual(md.usb_stick_verwerken(stick)["status"], "in_orde")


class WeTransferBijlageTest(unittest.TestCase):
    """2869 — binnengehaalde overdracht als externe bron registreren."""

    def test_registreert_de_binnengehaalde_map(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            bron = _maak_kaart(tmp, "wetransfer")
            uit = md.wetransfer_bijlage_innemen(bron, leverancier="Bureau Y",
                                                ophaaladres="https://we.tl/voorbeeld")
            self.assertEqual(uit["status"], "geregistreerd")
            self.assertEqual(uit["leverancier"], "Bureau Y")
            self.assertIn("WeTransfer", " ".join(uit["bewijs"]))


class TweedeUnitTest(unittest.TestCase):
    """2870 — tweede opname-eenheid samenvoegen tot één geheel."""

    def test_voegt_samen_en_meldt_conflict(self) -> None:
        uit = md.materiaal_van_tweede_unit_samenvoegen(
            eigen=["a1.mp4", "a2.mp4"], tweede=["a1.mp4", "b9.mp4"], prefix="B")
        self.assertEqual(uit["status"], "samengevoegd")
        self.assertEqual(len(uit["samenvoeging"]), 2)
        self.assertEqual(uit["conflicten"], ["a1.mp4"])
        self.assertEqual(uit["samenvoeging"][0]["nieuw"], "B_a1.mp4")
        self.assertEqual(uit["samenvoeging"][0]["origineel"], "a1.mp4")


class KleurprofielVanDerdenTest(unittest.TestCase):
    """2871 — kleurprofiel of LUT overnemen."""

    def test_neemt_een_lut_over_na_bevestiging(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            lut = Path(tmp) / "sfeer.cube"
            lut.write_text("LUT_3D_SIZE 2", encoding="utf-8")
            wacht = md.kleurprofiel_van_derden_overnemen(lut)
            self.assertEqual(wacht["status"], "wacht_op_bevestiging")
            uit = md.kleurprofiel_van_derden_overnemen(lut, bevestigd=True)
            self.assertEqual(uit["status"], "overgenomen")

    def test_wijst_een_verkeerde_extensie_af(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            bestand = Path(tmp) / "beeld.mov"
            bestand.write_bytes(b"x")
            self.assertEqual(md.kleurprofiel_van_derden_overnemen(bestand)["status"], "onbekend")


class VerplichteLeveringscheckTest(unittest.TestCase):
    """2872 — poortwachter voor de eigen opslag."""

    def test_keurt_een_leesbare_levering_goed(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            uit = md.verplichte_leveringscheck(_maak_kaart(tmp))
            self.assertEqual(uit["status"], "goedgekeurd")
            self.assertTrue(uit["formaten"])

    def test_weigert_een_levering_zonder_herkenbaar_formaat(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            bron = Path(tmp) / "raar"
            bron.mkdir()
            (bron / "iets.zzz").write_bytes(b"geen bekende kop")
            self.assertEqual(md.verplichte_leveringscheck(bron)["status"], "geweigerd")


class BronherkomstTest(unittest.TestCase):
    """2873 — per bestand vastleggen waar het vandaan komt."""

    def test_schrijft_per_bestand_een_regel(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            kaart = _maak_kaart(tmp)
            log = Path(tmp) / "herkomst.jsonl"
            uit = md.bronherkomst_vastleggen(kaart, leverancier="Studio X", log_pad=log)
            self.assertEqual(uit["status"], "vastgelegd")
            regels = md._lees_regels(log)
            self.assertEqual(len(regels), 2)
            self.assertEqual(regels[0]["leverancier"], "Studio X")
            self.assertEqual(regels[0]["gebeurtenis"], "bronherkomst")


class LeveringsbewijsTest(unittest.TestCase):
    """2874 — bewijs van ontvangst met controlesom per bestand."""

    def test_maakt_bewijs_met_echte_controlesommen(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            kaart = _maak_kaart(tmp)
            uitvoer = Path(tmp) / "bewijs.txt"
            uit = md.leveringsbewijs_genereren(kaart, leverancier="Studio X",
                                               uitvoer=uitvoer)
            self.assertEqual(uit["status"], "opgemaakt")
            self.assertEqual(len(uit["bestanden"]), 2)
            self.assertTrue(uit["totaal_bytes"] > 0)
            for regel in uit["bestanden"]:
                self.assertEqual(len(regel["sha256"]), 64)
            self.assertTrue(uitvoer.is_file())
            self.assertIn("Bewijs van ontvangst", uitvoer.read_text(encoding="utf-8"))


class ExterneBestandenHernoemenTest(unittest.TestCase):
    """2875 — eigen conventie, oorspronkelijke naam bewaard."""

    def test_hernoemt_en_bewaart_het_origineel(self) -> None:
        uit = md.externe_bestanden_hernoemen(["IMG_1.mov", "IMG_2.mov"], prefix="EXT")
        self.assertEqual(uit["status"], "hernoemd")
        self.assertEqual(uit["hernoemingen"][0]["nieuw"], "EXT_0001.mov")
        self.assertEqual(uit["hernoemingen"][0]["origineel"], "IMG_1.mov")

    def test_weigert_een_onbekend_veld_in_de_conventie(self) -> None:
        uit = md.externe_bestanden_hernoemen(["a.mov"], conventie="{onzin}_{nummer}{ext}")
        self.assertEqual(uit["status"], "geweigerd")


class QuarantaineTest(unittest.TestCase):
    """2876 — verdacht materiaal apart zetten, standaard zonder te verplaatsen."""

    def test_schrijft_registratie_zonder_iets_te_verplaatsen(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            bestand = Path(tmp) / "verdacht.mov"
            bestand.write_bytes(b"x")
            qmap = Path(tmp) / "quarantaine"
            uit = md.materiaal_in_quarantaine_plaatsen([str(bestand)], quarantainemap=qmap,
                                                       reden="onvolledig")
            self.assertEqual(uit["status"], "in_quarantaine")
            self.assertTrue(bestand.is_file())
            self.assertTrue((qmap / "QUARANTAINE.json").is_file())

    def test_verplaatst_wel_als_dat_expliciet_gevraagd_wordt(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            bestand = Path(tmp) / "verdacht.mov"
            bestand.write_bytes(b"x")
            qmap = Path(tmp) / "quarantaine"
            uit = md.materiaal_in_quarantaine_plaatsen([str(bestand)], quarantainemap=qmap,
                                                       reden="onvolledig", verplaats=True)
            self.assertFalse(bestand.exists())
            self.assertEqual(len(uit["verplaatst"]), 1)

    def test_weigert_zonder_reden(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            uit = md.materiaal_in_quarantaine_plaatsen(["x"], quarantainemap=Path(tmp) / "q",
                                                       reden="")
            self.assertEqual(uit["status"], "geweigerd")


class OnbekendeCodecTest(unittest.TestCase):
    """2877 — tonen welk formaat een levering gebruikt."""

    def test_herkent_een_bekende_container(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            kaart = _maak_kaart(tmp)
            bestand = kaart / "private" / "m4root" / "clip" / "clip0001.mp4"
            self.assertEqual(md.onbekende_codec_accepteren(bestand)["status"], "bekend")

    def test_bewijst_niets_bij_een_onbekende_kop(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            bestand = Path(tmp) / "raar.zzz"
            bestand.write_bytes(b"geen bekende ondertekening")
            uit = md.onbekende_codec_accepteren(bestand)
            self.assertEqual(uit["status"], "onbekend")
            self.assertTrue(uit["advies"])


class LeveringsafwijkingTest(unittest.TestCase):
    """2878 — afwijking van de afspraak melden."""

    def test_meldt_ontbrekend_en_onverwacht(self) -> None:
        uit = md.leveringsafwijking_melden(afgesproken=["kaart1", "kaart2"],
                                           ontvangen=["kaart1", "kaart3"])
        self.assertEqual(uit["status"], "afwijking")
        self.assertEqual(uit["ontbreekt"], ["kaart2"])
        self.assertEqual(uit["onverwacht"], ["kaart3"])

    def test_niets_te_melden_als_het_klopt(self) -> None:
        uit = md.leveringsafwijking_melden(afgesproken=["kaart1"], ontvangen=["kaart1"])
        self.assertEqual(uit["status"], "volgens_afspraak")
        self.assertEqual(uit["reden"], "")


class VertrouwdeLeveranciersTest(unittest.TestCase):
    """2879 — aanpasbare lijst van vertrouwde leveranciers."""

    def test_voegt_toe_en_verwijdert(self) -> None:
        uit = md.vertrouwde_leveranciers(toevoegen=["Studio X", "Bureau Y"])
        self.assertEqual(uit["leveranciers"], ["Bureau Y", "Studio X"])
        uit2 = md.vertrouwde_leveranciers(toevoegen=["Studio X"],
                                          verwijderen=["Bureau Y"])
        self.assertEqual(uit2["leveranciers"], ["Studio X"])

    def test_bewaart_de_lijst_in_een_register(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            register = Path(tmp) / "leveranciers.json"
            md.vertrouwde_leveranciers(register_pad=register, toevoegen=["Studio X"])
            uit = md.vertrouwde_leveranciers(register_pad=register)
            self.assertEqual(uit["leveranciers"], ["Studio X"])
            self.assertEqual(json.loads(register.read_text(encoding="utf-8")), ["Studio X"])


class MateriaalVanDerdenArchiverenTest(unittest.TestCase):
    """2880 — extern materiaal archiveren met aparte markering."""

    def test_markeert_elk_bestand_als_extern(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            kaart = _maak_kaart(tmp)
            register = Path(tmp) / "archief.jsonl"
            uit = md.materiaal_van_derden_archiveren(kaart, archief_pad=Path(tmp) / "archief",
                                                     leverancier="Studio X",
                                                     register_pad=register)
            self.assertEqual(uit["status"], "gearchiveerd")
            regels = md._lees_regels(register)
            self.assertEqual(len(regels), 2)
            self.assertEqual(regels[0]["markering"], "extern")
            self.assertEqual(regels[0]["leverancier"], "Studio X")


# ---------------------------------------------------------------------------
# De optietabel en de niet na te rekenen feiten
# ---------------------------------------------------------------------------

class OptietabelTest(unittest.TestCase):
    """De optietabel hoort de twintig opties van groep EP te bevatten."""

    def test_twintig_opties_met_nummers_2861_tot_2880(self) -> None:
        nummers = [nummer for nummer, _, _ in md.OPTIES]
        self.assertEqual(nummers, list(range(2861, 2881)))

    def test_elke_optie_wijst_naar_een_bestaande_functie(self) -> None:
        for _, _, functie in md.OPTIES:
            self.assertTrue(callable(getattr(md, functie, None)),
                            f"functie {functie} ontbreekt in de module")

    def test_elke_uitkomst_heeft_de_vaste_vorm(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            kaart = _maak_kaart(tmp)
            uitkomsten = [
                md.materiaal_van_derden_innemen(kaart, leverancier="X"),
                md.externe_levering_registreren(leverancier="X", bron=kaart, ontvangen="2026-01-01"),
                md.kaart_van_ander_bedrijf_lezen(kaart),
                md.droneleverancier_materiaal_innemen(kaart),
                md.materiaal_uit_buitenland_verwerken(kaart),
                md.onbekende_camera_behandelen(kaart),
                md.externe_harde_schijf_innemen(kaart),
                md.usb_stick_verwerken(kaart),
                md.wetransfer_bijlage_innemen(kaart),
                md.materiaal_van_tweede_unit_samenvoegen(["a"], ["b"]),
                md.verplichte_leveringscheck(kaart),
                md.leveringsafwijking_melden(afgesproken=["a"], ontvangen=["a"]),
                md.vertrouwde_leveranciers(),
                md.onbekende_codec_accepteren(kaart / "private" / "m4root" / "clip" / "clip0001.mp4"),
            ]
            for uit in uitkomsten:
                for veld in ("nummer", "status", "bewijs", "reden"):
                    self.assertIn(veld, uit)
                self.assertIsInstance(uit["bewijs"], list)

    def test_nog_na_te_gaan_heeft_altijd_een_reden(self) -> None:
        self.assertTrue(md.NOG_NA_TE_GAAN)
        for punt in md.NOG_NA_TE_GAAN:
            self.assertTrue(punt["onderwerp"])
            self.assertTrue(punt["waarom"])

    def test_beschrijf_toont_de_twintig_opties(self) -> None:
        tekst = md.beschrijf()
        self.assertIn("2861", tekst)
        self.assertIn("2880", tekst)


if __name__ == "__main__":
    unittest.main()
