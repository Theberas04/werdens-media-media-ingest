"""Tests voor de controlesommen van groep K (500-boek 203 en 204).

Deze tests toetsen de **eigen** (pure-Python) implementaties uit `controlesommen`,
niet de pakketten: de functies met ``_puur`` in de naam worden aangeroepen, zodat
de uitkomst ook op een machine zonder ``blake3`` of ``xxhash`` bewezen wordt.

Hoe de uitkomst is nagegaan — eerlijk, want dit is het punt van de module:

* De vaste waarden hieronder zijn voor de **lege invoer** en voor ``"abc"`` de
  **officiële toetsingswaarden** van BLAKE3 respectievelijk XXH3 (seed 0). Voor de
  overige lengtes (0, 1, 64, 65, 1024, 1025, 100000 byte) komt de verwachte
  waarde uit de **officiële pakketten** ``blake3`` 1.0.12 en ``xxhash`` 4.1.0, die
  in een tijdelijke map geïnstalleerd waren; de eigen code is daar byte voor byte
  tegen nagegaan over lengtes van 0 tot en met 100000 byte (inclusief invoer
  langer dan één chunk van 1024 byte, zodat de boomstructuur en de accumulator-lus
  echt geraakt worden).
* Staat het pakket op de machine, dan vergelijkt ``PakketVergelijkingTest`` de
  eigen uitkomst nog eens rechtstreeks met het pakket over de randen; staat het er
  niet, dan wordt die klasse overgeslagen en zegt de testrunner dat.
* Bewijst een test hier alleen de **vorm** (32 byte / 16 hextekens) en de
  onderlinge **consistentie** (incrementeel gelijk aan in één keer, determinisme)?
  Dan is dat omdat het pakket ontbreekt; de vaste waarden hierboven blijven dan
  staan als regressie op echte waarden.

De randen die geraakt worden: leeg, 1 byte, precies 64 byte (één blok), 65 byte
(net over een blok), precies 1024 byte (één chunk), 1025 byte (net over een
chunk) en 100000 byte (een lange invoer).
"""
from __future__ import annotations

import unittest

from inname import controlesommen
def patroon(lengte: int) -> bytes:
    """Deterministische invoer van de gevraagde lengte, dezelfde als in het verslag."""
    return bytes(((i * 131 + 7) & 0xFF) for i in range(lengte))


#: Verwachte BLAKE3-samenvattingen (hex) voor `patroon(n)`; nagegaan tegen het
#: officiële pakket ``blake3`` 1.0.12.
BLAKE3_WAARDEN = {
    0: "af1349b9f5f9a1a6a0404dea36dcc9499bcb25c9adc112b7cc9a93cae41f3262",
    1: "448bd8dd9624154a690f8e84dc52d6f633ba7cd545c4d3c9b4e0f6a2f6fa71f4",
    64: "69b67daeacd7d246f6e3541fab4c7ec315ec1ceb7833b38540fd3e53e91f5e25",
    65: "b9441b8961c1528e9b1eb8679c9416b3b5f94ca20eb601dcfc463e6f347e5268",
    1024: "b017ef5fc657b7dfff99ea58e6c8c5ceadcebe091567682530cb66a07fc8c94c",
    1025: "96afeacb2c9bcac416a0457d8d1ceddc7452670746a461a25b3266d83f703e8f",
    100000: "d7b64adef976f50a9b40fca4af8a7d17e854c35dffff84c8a06ceaf51c048ffa",
}

#: Verwachte XXH3-64-waarden (hex) voor `patroon(n)`; nagegaan tegen het officiële
#: pakket ``xxhash`` 4.1.0 (seed 0).
XXH3_WAARDEN = {
    0: "2d06800538d394c2",
    1: "4c5cca45d0f4811f",
    64: "1291d2d4042330dd",
    65: "97c6bf83217e5ec9",
    1024: "70bd377d9574f4bb",
    1025: "66c4487c41e127a7",
    100000: "14ce8d6fc2c4868b",
}

#: Officiële toetsingswaarden voor ``"abc"``: BLAKE3 en XXH3-64 met seed 0.
BLAKE3_ABC = "6437b3ac38465133ffb63b75273a8db548c558465d79db03fd359c6cd5bd9d85"
XXH3_ABC = "78af5f94892f3950"


class Blake3Test(unittest.TestCase):
    """203 — de eigen BLAKE3-implementatie."""

    def test_lege_invoer_klopt_met_de_officiele_waarde(self) -> None:
        self.assertEqual(controlesommen.blake3_hexdigest(b"", gebruik_pakket=False),
                         BLAKE3_WAARDEN[0])

    def test_abc_klopt_met_de_officiele_waarde(self) -> None:
        self.assertEqual(
            controlesommen.blake3_hexdigest(b"abc", gebruik_pakket=False), BLAKE3_ABC)

    def test_randlengtes_kloppen_met_de_nagerekende_waarden(self) -> None:
        for lengte, verwacht in BLAKE3_WAARDEN.items():
            with self.subTest(lengte=lengte):
                uit = controlesommen.blake3_hexdigest(patroon(lengte), gebruik_pakket=False)
                self.assertEqual(uit, verwacht)

    def test_uitvoer_is_altijd_32_byte(self) -> None:
        for lengte in (0, 1, 64, 65, 1024, 1025, 100000):
            with self.subTest(lengte=lengte):
                self.assertEqual(len(controlesommen.blake3_puur(patroon(lengte))), 32)

    def test_incrementeel_in_stukjes_van_drie_geeft_hetzelfde(self) -> None:
        for lengte in (0, 1, 3, 65, 1025, 5000, 100000):
            with self.subTest(lengte=lengte):
                data = patroon(lengte)
                hasher = controlesommen.Blake3(gebruik_pakket=False)
                for i in range(0, lengte, 3):
                    hasher.update(data[i:i + 3])
                self.assertEqual(hasher.hexdigest(),
                                 controlesommen.blake3_hexdigest(data, gebruik_pakket=False))

    def test_tweemaal_dezelfde_invoer_geeft_hetzelfde(self) -> None:
        data = patroon(3000)
        self.assertEqual(controlesommen.blake3_puur(data),
                         controlesommen.blake3_puur(data))

    def test_openbare_functie_en_eigen_implementatie_geven_hetzelfde(self) -> None:
        data = patroon(4096)
        self.assertEqual(controlesommen.blake3(data), controlesommen.blake3_puur(data))


class Xxh3Test(unittest.TestCase):
    """204 — de eigen XXH3-64 (seed 0)."""

    def test_lege_invoer_klopt_met_de_officiele_waarde(self) -> None:
        self.assertEqual(controlesommen.xxh3_64_hexdigest(b"", gebruik_pakket=False),
                         XXH3_WAARDEN[0])

    def test_abc_klopt_met_de_officiele_waarde(self) -> None:
        self.assertEqual(
            controlesommen.xxh3_64_hexdigest(b"abc", gebruik_pakket=False), XXH3_ABC)

    def test_randlengtes_kloppen_met_de_nagerekende_waarden(self) -> None:
        for lengte, verwacht in XXH3_WAARDEN.items():
            with self.subTest(lengte=lengte):
                uit = controlesommen.xxh3_64_hexdigest(patroon(lengte), gebruik_pakket=False)
                self.assertEqual(uit, verwacht)

    def test_uitvoer_is_altijd_acht_byte(self) -> None:
        for lengte in (0, 1, 64, 65, 1024, 1025, 100000):
            with self.subTest(lengte=lengte):
                waarde = controlesommen.xxh3_64_puur(patroon(lengte))
                self.assertTrue(0 <= waarde <= 0xFFFFFFFFFFFFFFFF)
                self.assertEqual(len(f"{waarde:016x}"), 16)

    def test_de_drie_invoerwegen_worden_geraakt(self) -> None:
        # kort (0..16), middellang (17..128) en lang (>128) mogen niet samenvallen
        self.assertEqual(len({controlesommen.xxh3_64_hexdigest(patroon(n), gebruik_pakket=False)
                              for n in (0, 17, 129, 1024)}), 4)

    def test_incrementeel_in_stukjes_van_drie_geeft_hetzelfde(self) -> None:
        for lengte in (0, 1, 3, 65, 1025, 5000, 100000):
            with self.subTest(lengte=lengte):
                data = patroon(lengte)
                hasher = controlesommen.Xxh3(gebruik_pakket=False)
                for i in range(0, lengte, 3):
                    hasher.update(data[i:i + 3])
                self.assertEqual(hasher.hexdigest(),
                                 controlesommen.xxh3_64_hexdigest(data, gebruik_pakket=False))

    def test_openbare_functie_en_eigen_implementatie_geven_hetzelfde(self) -> None:
        data = patroon(4096)
        self.assertEqual(controlesommen.xxh3_64(data), controlesommen.xxh3_64_puur(data))

    def test_een_andere_seed_wordt_geweigerd(self) -> None:
        with self.assertRaises(ValueError):
            controlesommen.xxh3_64_puur(b"iets", seed=1)
        with self.assertRaises(ValueError):
            controlesommen.Xxh3(seed=42, gebruik_pakket=False)


class PakketVergelijkingTest(unittest.TestCase):
    """Vergelijkt de eigen uitkomst rechtstreeks met het pakket, als dat er is.

    Zonder pakket worden deze tests overgeslagen; op de gewone Windows-installatie
    zonder ``blake3``/``xxhash`` bewijzen de vaste waarden hierboven de uitkomst.
    """

    def setUp(self) -> None:
        self.blake3_pakket = controlesommen._laad_blake3()
        self.xxhash_pakket = controlesommen._laad_xxhash()

    def test_blake3_eigen_code_gelijk_aan_pakket(self) -> None:
        if self.blake3_pakket is None:
            self.skipTest("pakket 'blake3' niet aanwezig")
        for lengte in (0, 1, 3, 64, 65, 1024, 1025, 4096, 100000):
            with self.subTest(lengte=lengte):
                data = patroon(lengte)
                self.assertEqual(controlesommen.blake3_puur(data),
                                 self.blake3_pakket.blake3(data).digest())

    def test_xxh3_eigen_code_gelijk_aan_pakket(self) -> None:
        if self.xxhash_pakket is None:
            self.skipTest("pakket 'xxhash' niet aanwezig")
        for lengte in (0, 1, 3, 64, 65, 1024, 1025, 4096, 100000):
            with self.subTest(lengte=lengte):
                data = patroon(lengte)
                self.assertEqual(controlesommen.xxh3_64_puur(data),
                                 self.xxhash_pakket.xxh3_64(data).intdigest())


class OptiesTest(unittest.TestCase):
    """De optietabel en de beschrijving."""

    def test_opties_bevat_203_en_204(self) -> None:
        nummers = [nummer for nummer, _, _ in controlesommen.OPTIES]
        self.assertEqual(nummers, [203, 204])

    def test_beschrijf_noemt_elke_optie(self) -> None:
        tekst = controlesommen.beschrijf()
        for nummer, titel, functienaam in controlesommen.OPTIES:
            with self.subTest(nummer=nummer):
                self.assertIn(str(nummer), tekst)
                self.assertIn(titel, tekst)
                self.assertIn(functienaam, tekst)

    def test_elke_functienaam_in_de_tabel_bestaat_echt(self) -> None:
        for _, _, functienaam in controlesommen.OPTIES:
            with self.subTest(functie=functienaam):
                self.assertTrue(callable(getattr(controlesommen, functienaam, None)))


if __name__ == "__main__":
    unittest.main()
