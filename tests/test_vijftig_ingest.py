"""Tests voor groepen A en B van het 50-boek (opties 1, 3, 5, 6, 7, 12-16)."""
from __future__ import annotations

import tempfile
import unittest
from pathlib import Path

from werkspoor import vijftig_ingest
class DroogloopTest(unittest.TestCase):
    def setUp(self) -> None:
        self.bron = Path(tempfile.mkdtemp())
        self.doel = self.bron.parent / (self.bron.name + "-doel")
        (self.bron / "sub").mkdir()
        (self.bron / "clip001.mov").write_bytes(b"a" * 10)
        (self.bron / "sub" / "clip002.mov").write_bytes(b"b" * 20)

    def test_droogloop_bouwt_de_lijst_zonder_iets_te_schrijven(self) -> None:
        uit = vijftig_ingest.droogloop(self.bron, self.doel)
        self.assertFalse(uit["geschreven"])
        self.assertEqual(uit["aantal"], 2)
        self.assertEqual(uit["bytes"], 30)
        self.assertFalse(self.doel.exists())

    def test_droogloop_neemt_doelpaden_mee(self) -> None:
        uit = vijftig_ingest.droogloop(self.bron, self.doel)
        doelen = {Path(regel["doel"]).name for regel in uit["lijst"]}
        self.assertEqual(doelen, {"clip001.mov", "clip002.mov"})

    def test_droogloop_slaat_uitgesloten_namen_over(self) -> None:
        uit = vijftig_ingest.droogloop(self.bron, self.doel, uitsluit=("clip001.mov",))
        self.assertEqual(uit["aantal"], 1)

    def test_droogloop_weigert_een_bron_die_geen_map_is(self) -> None:
        with self.assertRaises(NotADirectoryError):
            vijftig_ingest.droogloop(self.bron / "bestaat-niet", self.doel)


class ControlesomKeuzeTest(unittest.TestCase):
    def test_sha256_behoudt_de_norm_zonder_waarschuwing(self) -> None:
        uit = vijftig_ingest.controlesom_keuze(1000)
        self.assertEqual(uit["algoritme"], "sha256")
        self.assertEqual(uit["waarschuwing"], "")

    def test_snellere_variant_krijgt_een_waarschuwing(self) -> None:
        uit = vijftig_ingest.controlesom_keuze(1000, algoritme="crc32")
        self.assertEqual(uit["algoritme"], "crc32")
        self.assertIn("niet SHA-256", uit["waarschuwing"])
        self.assertIn("crc32", uit["tekst"].lower() + uit["algoritme"])

    def test_extreem_volume_stelt_een_snellere_variant_voor(self) -> None:
        uit = vijftig_ingest.controlesom_keuze(vijftig_ingest.EXTREEM_VOLUME + 1)
        self.assertIn("snellere controlesom", uit["sneller_voorstel"])

    def test_onbekende_controlesom_wordt_geweigerd(self) -> None:
        with self.assertRaises(ValueError):
            vijftig_ingest.controlesom_keuze(1000, algoritme="bedrog")


class MinimaleBestandsgrootteTest(unittest.TestCase):
    def test_markeert_lege_en_kleine_bestanden_apart(self) -> None:
        map_ = Path(tempfile.mkdtemp())
        (map_ / "leeg.mov").write_bytes(b"")
        (map_ / "klein.mov").write_bytes(b"x" * 10)
        (map_ / "goed.mov").write_bytes(b"x" * (2 * 1024 * 1024))
        uit = vijftig_ingest.minimale_bestandsgrootte(map_)
        self.assertEqual(uit["leeg"], ["leeg.mov"])
        self.assertEqual([k["pad"] for k in uit["klein"]], ["klein.mov"])
        self.assertFalse(uit["schoon"])

    def test_schone_map_als_niets_verdacht_is(self) -> None:
        map_ = Path(tempfile.mkdtemp())
        (map_ / "goed.mov").write_bytes(b"x" * (2 * 1024 * 1024))
        uit = vijftig_ingest.minimale_bestandsgrootte(map_)
        self.assertTrue(uit["schoon"])
        self.assertIn("Geen lege", uit["tekst"])

    def test_weigert_een_map_die_niet_bestaat(self) -> None:
        with self.assertRaises(NotADirectoryError):
            vijftig_ingest.minimale_bestandsgrootte(Path(tempfile.mkdtemp()) / "weg")


class TweePersoonscontroleTest(unittest.TestCase):
    def test_tweede_persoon_keurt_goed(self) -> None:
        uit = vijftig_ingest.twee_persoonscontrole("Tom", "Sanne")
        self.assertTrue(uit["goedgekeurd"])

    def test_dezelfde_persoon_keurt_niet_goed(self) -> None:
        uit = vijftig_ingest.twee_persoonscontrole("Tom", "tom")
        self.assertFalse(uit["goedgekeurd"])
        self.assertIn("tweede persoon", uit["tekst"])

    def test_lege_naam_wordt_geweigerd(self) -> None:
        with self.assertRaises(ValueError):
            vijftig_ingest.twee_persoonscontrole("Tom", "")


class KaartIDControleTest(unittest.TestCase):
    GESCHIEDENIS = [
        {"kaart_id": "A-01", "datum": "2026-12-01"},
        {"kaart_id": "A-01", "datum": "2026-12-10"},
        {"kaart_id": "B-02", "datum": "2026-12-11"},
    ]

    def test_herkent_een_eerder_ingenomen_kaart(self) -> None:
        uit = vijftig_ingest.kaart_id_controle("A-01", self.GESCHIEDENIS)
        self.assertTrue(uit["eerder_ingenomen"])
        self.assertEqual(len(uit["treffers"]), 2)
        self.assertEqual(uit["laatste"]["datum"], "2026-12-10")
        self.assertEqual(len(uit["naast_elkaar"]), 2)

    def test_nieuwe_kaart_geeft_geen_waarschuwing(self) -> None:
        uit = vijftig_ingest.kaart_id_controle("C-03", self.GESCHIEDENIS)
        self.assertFalse(uit["eerder_ingenomen"])


class NasBestemmingTest(unittest.TestCase):
    def setUp(self) -> None:
        self.bron = Path(tempfile.mkdtemp())
        self.server = Path(tempfile.mkdtemp())
        (self.bron / "sub").mkdir()
        (self.bron / "a.mov").write_bytes(b"x" * 100)
        (self.bron / "sub" / "b.mov").write_bytes(b"y" * 200)

    def test_schrijft_een_echte_extra_kopie_naar_de_server(self) -> None:
        uit = vijftig_ingest.nas_bestemming(self.bron, server_pad=self.server)
        self.assertEqual(uit["aantal"], 2)
        self.assertEqual(uit["bytes"], 300)
        self.assertTrue((self.server / "a.mov").is_file())
        self.assertTrue((self.server / "sub" / "b.mov").is_file())
        self.assertEqual((self.server / "a.mov").read_bytes(), b"x" * 100)

    def test_weigert_een_serverpad_dat_niet_bestaat(self) -> None:
        with self.assertRaises(NotADirectoryError):
            vijftig_ingest.nas_bestemming(self.bron, server_pad=self.server / "weg")

    def test_slaat_uitgesloten_bestanden_over(self) -> None:
        uit = vijftig_ingest.nas_bestemming(self.bron, server_pad=self.server,
                                            uitsluit=("a.mov",))
        self.assertEqual(uit["aantal"], 1)


class MaakMappenAanTest(unittest.TestCase):
    def test_maakt_productie_en_kaartmappen_volgens_de_conventie(self) -> None:
        wortel = Path(tempfile.mkdtemp())
        uit = vijftig_ingest.maak_mappen_aan(wortel, productie="ProductieX",
                                             kaarten=("A001", "A002"))
        self.assertTrue((wortel / "ProductieX").is_dir())
        self.assertTrue((wortel / "ProductieX" / "A001").is_dir())
        self.assertTrue((wortel / "ProductieX" / "A002").is_dir())
        self.assertEqual(uit["kaartmappen"],
                         [str(wortel / "ProductieX" / "A001"),
                          str(wortel / "ProductieX" / "A002")])

    def test_tweede_keer_aanmaken_is_geen_fout(self) -> None:
        wortel = Path(tempfile.mkdtemp())
        vijftig_ingest.maak_mappen_aan(wortel, productie="P", kaarten=("A001",))
        uit = vijftig_ingest.maak_mappen_aan(wortel, productie="P", kaarten=("A001",))
        self.assertTrue((wortel / "P" / "A001").is_dir())
        self.assertEqual(len(uit["gemaakt"]), 2)


class _Nabootsing:
    """Bootst het resultaat van een uitgevoerde opdracht na."""

    def __init__(self, returncode: int) -> None:
        self.returncode = returncode
        self.stdout = ""
        self.stderr = ""


class VeiligOntkoppelenTest(unittest.TestCase):
    def setUp(self) -> None:
        self.kaart = Path(tempfile.mkdtemp())

    def test_koppelt_los_met_umount(self) -> None:
        opdrachten: list[list[str]] = []

        def runner(cmd, **kwargs):
            opdrachten.append(cmd)
            return _Nabootsing(0)

        uit = vijftig_ingest.veilig_ontkoppelen(self.kaart, runner=runner)
        self.assertTrue(uit["ontkoppeld"])
        self.assertEqual(opdrachten[0][0], "umount")

    def test_valt_terug_op_eject_als_umount_mislukt(self) -> None:
        opdrachten: list[list[str]] = []

        def runner(cmd, **kwargs):
            opdrachten.append(cmd)
            return _Nabootsing(0 if cmd[0] == "eject" else 1)

        uit = vijftig_ingest.veilig_ontkoppelen(self.kaart, runner=runner)
        self.assertTrue(uit["ontkoppeld"])
        self.assertEqual([cmd[0] for cmd in opdrachten], ["umount", "eject"])

    def test_meldt_het_eerlijk_als_loskoppelen_niet_lukt(self) -> None:
        def runner(cmd, **kwargs):
            return _Nabootsing(1)

        uit = vijftig_ingest.veilig_ontkoppelen(self.kaart, runner=runner)
        self.assertFalse(uit["ontkoppeld"])
        self.assertIn("handmatig", uit["tekst"])

    def test_weigert_iets_dat_niet_bestaat(self) -> None:
        with self.assertRaises(FileNotFoundError):
            vijftig_ingest.veilig_ontkoppelen(self.kaart / "weg")


class TweeKaartenParallelTest(unittest.TestCase):
    def setUp(self) -> None:
        self.bron_a = Path(tempfile.mkdtemp())
        self.bron_b = Path(tempfile.mkdtemp())
        (self.bron_a / "a1.mov").write_bytes(b"a" * 50)
        (self.bron_b / "b1.mov").write_bytes(b"b" * 70)
        (self.bron_b / "b2.mov").write_bytes(b"b" * 30)

    def test_neemt_twee_kaarten_naar_aparte_mappen_in(self) -> None:
        doel_a = Path(tempfile.mkdtemp())
        doel_b = Path(tempfile.mkdtemp())
        uit = vijftig_ingest.twee_kaarten_parallel(self.bron_a, self.bron_b, doel_a, doel_b)
        self.assertEqual(uit["kaart_a"]["aantal"], 1)
        self.assertEqual(uit["kaart_b"]["aantal"], 2)
        self.assertTrue((doel_a / "a1.mov").is_file())
        self.assertTrue((doel_b / "b2.mov").is_file())
        self.assertEqual(uit["totaal_bytes"], 150)

    def test_verdeelt_over_twee_lezers(self) -> None:
        uit = vijftig_ingest.twee_kaarten_parallel(
            self.bron_a, self.bron_b, Path(tempfile.mkdtemp()), Path(tempfile.mkdtemp()))
        self.assertEqual(len(uit["werkverdeling"]), 2)
        self.assertTrue(uit["advies"])

    def test_weigert_minder_dan_twee_lezers(self) -> None:
        with self.assertRaises(ValueError):
            vijftig_ingest.twee_kaarten_parallel(
                self.bron_a, self.bron_b, Path(tempfile.mkdtemp()),
                Path(tempfile.mkdtemp()), lezers=1)


class BlokniveauVerificatieTest(unittest.TestCase):
    def setUp(self) -> None:
        self.map = Path(tempfile.mkdtemp())

    def test_identieke_bestanden_zijn_gelijk(self) -> None:
        data = b"x" * 5000
        (self.map / "a.bin").write_bytes(data)
        (self.map / "b.bin").write_bytes(data)
        uit = vijftig_ingest.blokniveau_verificatie(self.map / "a.bin", self.map / "b.bin")
        self.assertTrue(uit["gelijk"])
        self.assertEqual(uit["verschil_op"], -1)

    def test_een_verschil_wordt_op_byte_niveau_aangewezen(self) -> None:
        a = bytearray(b"x" * 5000)
        b = bytearray(b"x" * 5000)
        b[1234] = ord("y")
        (self.map / "a.bin").write_bytes(bytes(a))
        (self.map / "b.bin").write_bytes(bytes(b))
        uit = vijftig_ingest.blokniveau_verificatie(self.map / "a.bin", self.map / "b.bin")
        self.assertFalse(uit["gelijk"])
        self.assertEqual(uit["verschil_op"], 1234)

    def test_verschillende_grootte_stopt_meteen(self) -> None:
        (self.map / "a.bin").write_bytes(b"x" * 10)
        (self.map / "b.bin").write_bytes(b"x" * 20)
        uit = vijftig_ingest.blokniveau_verificatie(self.map / "a.bin", self.map / "b.bin")
        self.assertFalse(uit["gelijk"])
        self.assertIn("grootte", uit["tekst"])


class TabelTest(unittest.TestCase):
    def test_opties_dekt_de_tien_functies(self) -> None:
        self.assertEqual(len(vijftig_ingest.OPTIES), 10)
        for nummer, titel, functie in vijftig_ingest.OPTIES:
            self.assertTrue(callable(getattr(vijftig_ingest, functie)),
                            f"{functie} ontbreekt")

    def test_beschrijf_toont_beide_groepen_en_functienamen(self) -> None:
        tekst = vijftig_ingest.beschrijf()
        self.assertIn("Ingest en veiligheid", tekst)
        self.assertIn("Opslag en hardware", tekst)
        self.assertIn("droogloop()", tekst)
        self.assertIn("blokniveau_verificatie()", tekst)


if __name__ == "__main__":
    unittest.main()
