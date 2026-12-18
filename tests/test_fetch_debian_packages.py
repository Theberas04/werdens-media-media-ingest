"""Tests voor tools/fetch_debian_packages.py.

Deze tests raken het netwerk niet aan en schrijven niets buiten een tijdelijke map. Ze gebruiken een
kleine nagemaakte pakketindex met dezelfde opbouw als Packages.xz (Package, Depends, Pre-Depends,
Filename) en toetsen het lezen, het uitlezen van de afhankelijkheden, de sluiting over meerdere
niveaus, een kringloop, overgeslagen virtuele pakketten, het overslaan van al geïnstalleerde
pakketten en het weigeren van een kwaadaardige bestandsnaam.
"""
from __future__ import annotations

import datetime
import lzma
import sys
import tempfile
import unittest
from pathlib import Path

WORTEL = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(WORTEL / "tools"))

from fetch_debian_packages import (  # noqa: E402
    IndexFout,
    _index_is_jong,
    _namen,
    controleer_bestandsnaam,
    lees_index,
    lees_index_pad,
    sluiting,
    splits_nodig,
)

#: Een kleine nagemaakte index. De opbouw is precies die van Packages.xz.
VOORBEELD = """\
Package: alpha
Version: 1.0
Depends: libx (>= 1.2) | liby, beta [amd64], ${misc:Depends}
Filename: pool/main/a/alpha/alpha_1.0_amd64.deb

Package: beta
Version: 2.0
Pre-Depends: gamma
Depends: gamma
Filename: pool/main/b/beta/beta_2.0_amd64.deb

Package: gamma
Version: 3.0
Filename: pool/main/g/gamma/gamma_3.0_amd64.deb

Package: libx
Version: 1.2
Filename: pool/main/l/libx/libx_1.2_amd64.deb

Package: liby
Version: 1.3
Filename: pool/main/l/liby/liby_1.3_amd64.deb

Package: kring
Version: 1.0
Depends: lus
Filename: pool/main/k/kring/kring_1.0_amd64.deb

Package: lus
Version: 1.0
Depends: kring
Filename: pool/main/l/lus/lus_1.0_amd64.deb
"""


class IndexLezenTest(unittest.TestCase):
    """Het lezen van de pakketindex."""

    def test_lees_index_geeft_de_pakketten_terug(self) -> None:
        index = lees_index(VOORBEELD)
        self.assertIn("alpha", index)
        self.assertEqual(index["alpha"]["Version"], "1.0")
        self.assertEqual(index["alpha"]["Filename"], "pool/main/a/alpha/alpha_1.0_amd64.deb")
        self.assertIn("Pre-Depends", index["beta"])

    def test_lees_index_van_een_xz_bestand(self) -> None:
        with tempfile.TemporaryDirectory() as tijdelijk:
            pad = Path(tijdelijk) / "Packages.xz"
            pad.write_bytes(lzma.compress(VOORBEELD.encode("utf-8")))
            index = lees_index_pad(pad)
        self.assertEqual(sorted(index), ["alpha", "beta", "gamma", "kring", "libx", "liby", "lus"])

    def test_lege_regels_en_ontbrekend_veld_worden_verdraaid(self) -> None:
        index = lees_index("\n\nPackage: een\nVersion: 1\n\n\n")
        self.assertEqual(list(index), ["een"])


class AfhankelijkhedenTest(unittest.TestCase):
    """Het uitlezen van Depends en Pre-Depends."""

    def test_alternatieven_versie_en_architectuur_en_variant(self) -> None:
        namen = _namen("libx (>= 1.2) | liby, beta [amd64], ${misc:Depends}")
        self.assertEqual(namen, ["libx", "beta"])

    def test_varianten_alleen_worden_overgeslagen(self) -> None:
        self.assertEqual(_namen("${shlibs:Depends}, ${misc:Depends}"), [])

    def test_meerdere_eisen_en_versie_zonder_spatie(self) -> None:
        self.assertEqual(_namen("a(>= 1.0), b"), ["a", "b"])

    def test_leeg_veld_geeft_geen_namen(self) -> None:
        self.assertEqual(_namen(""), [])
        self.assertEqual(_namen(None), [])


class SluitingTest(unittest.TestCase):
    """Het uitrekenen van de hele afhankelijkheidsboom."""

    def setUp(self) -> None:
        self.index = lees_index(VOORBEELD)

    def test_sluiting_over_meerdere_niveaus(self) -> None:
        nodig, overgeslagen = sluiting(self.index, ("alpha",))
        self.assertEqual(nodig[0], "alpha")
        self.assertIn("beta", nodig)
        self.assertIn("gamma", nodig)
        self.assertIn("libx", nodig)
        # Alleen het eerste alternatief van "libx | liby" telt mee.
        self.assertNotIn("liby", nodig)
        self.assertEqual(overgeslagen, [])

    def test_pre_depends_telt_mee(self) -> None:
        nodig, _ = sluiting(self.index, ("beta",))
        self.assertIn("gamma", nodig)

    def test_kringloop_loopt_niet_eindeloos(self) -> None:
        nodig, overgeslagen = sluiting(self.index, ("kring",))
        self.assertEqual(sorted(nodig), ["kring", "lus"])
        self.assertEqual(overgeslagen, [])

    def test_onbekend_pakket_wordt_overgeslagen(self) -> None:
        index = lees_index("Package: een\nDepends: virtueel\nFilename: pool/main/e/een/een.deb\n")
        nodig, overgeslagen = sluiting(index, ("een",))
        self.assertEqual(nodig, ["een"])
        self.assertEqual(overgeslagen, ["virtueel"])

    def test_zaad_dat_niet_in_de_index_staat_wordt_overgeslagen(self) -> None:
        nodig, overgeslagen = sluiting(self.index, ("bestaatniet",))
        self.assertEqual(nodig, [])
        self.assertEqual(overgeslagen, ["bestaatniet"])


class OverslaanTest(unittest.TestCase):
    """Het overslaan van al geïnstalleerde pakketten."""

    def test_splits_nodig_met_een_vervangbare_functie(self) -> None:
        index = lees_index(VOORBEELD)
        nodig, _ = sluiting(index, ("alpha",))
        geinstalleerd = {"gamma", "libx"}
        te_halen, uitgesloten = splits_nodig(index, nodig, lambda naam: naam in geinstalleerd)
        self.assertNotIn("gamma", te_halen)
        self.assertNotIn("libx", te_halen)
        self.assertIn("gamma", uitgesloten)
        self.assertIn("libx", uitgesloten)
        self.assertIn("alpha", te_halen)

    def test_alles_al_geinstalleerd(self) -> None:
        index = lees_index(VOORBEELD)
        nodig, _ = sluiting(index, ("alpha",))
        te_halen, uitgesloten = splits_nodig(index, nodig, lambda naam: True)
        self.assertEqual(te_halen, [])
        self.assertEqual(sorted(uitgesloten), sorted(nodig))


class BestandsnaamTest(unittest.TestCase):
    """Het weigeren van een kwaadaardige bestandsnaam."""

    def test_kwaadaardige_bestandsnaam_met_punt_punt_wordt_geweigerd(self) -> None:
        with self.assertRaises(IndexFout):
            controleer_bestandsnaam("pool/main/../../etc/passwd")

    def test_bestandsnaam_zonder_pool_wordt_geweigerd(self) -> None:
        with self.assertRaises(IndexFout):
            controleer_bestandsnaam("etc/passwd")

    def test_lege_bestandsnaam_wordt_geweigerd(self) -> None:
        with self.assertRaises(IndexFout):
            controleer_bestandsnaam("")

    def test_gewone_bestandsnaam_komt_er_door(self) -> None:
        naam = "pool/main/a/alpha/alpha_1.0_amd64.deb"
        self.assertEqual(controleer_bestandsnaam(naam), naam)


class IndexDatumTest(unittest.TestCase):
    """Het hergebruiken van de index op basis van de datum."""

    def test_stempel_van_vandaag_is_jong(self) -> None:
        with tempfile.TemporaryDirectory() as tijdelijk:
            stempel = Path(tijdelijk) / "Packages.datum"
            stempel.write_text(datetime.date.today().isoformat(), encoding="utf-8")
            self.assertTrue(_index_is_jong(stempel))

    def test_stempel_van_gisteren_is_niet_jong(self) -> None:
        with tempfile.TemporaryDirectory() as tijdelijk:
            stempel = Path(tijdelijk) / "Packages.datum"
            gisteren = datetime.date.today() - datetime.timedelta(days=1)
            stempel.write_text(gisteren.isoformat(), encoding="utf-8")
            self.assertFalse(_index_is_jong(stempel))

    def test_ontbrekende_stempel_is_niet_jong(self) -> None:
        with tempfile.TemporaryDirectory() as tijdelijk:
            stempel = Path(tijdelijk) / "Packages.datum"
            self.assertFalse(_index_is_jong(stempel))


if __name__ == "__main__":
    unittest.main()
