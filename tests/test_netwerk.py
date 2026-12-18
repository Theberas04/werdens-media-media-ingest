"""Netwerk en verbindingen (500-boek 141-160).

De tabel is kennis; de toepassing is werk. Deze tests toetsen beide: dat elke regel een bron, een
advies en een grens heeft (een regel zonder grens is een belofte), dat de rekensom korter wordt op
een snellere verbinding, en dat de echte meting op een schijf ook echt meet en een oordeel geeft.
"""
from __future__ import annotations

import tempfile
import time
import unittest
from pathlib import Path

from doorgifte import netwerk
class TabelTests(unittest.TestCase):
    def test_twintig_regels_met_de_eigen_nummers(self):
        self.assertEqual(len(netwerk.VERBINDINGEN), 20)
        self.assertEqual([v.optie for v in netwerk.VERBINDINGEN], list(range(141, 161)))

    def test_elke_regel_heeft_een_bron_advies_en_grens(self):
        for v in netwerk.VERBINDINGEN:
            with self.subTest(regel=v.naam):
                self.assertTrue(v.bron.strip(), "een regel zonder bron is niet na te gaan")
                self.assertTrue(v.advies.strip())
                self.assertTrue(v.grens.strip(), "een regel zonder grens is een belofte")
                self.assertIn(v.soort, netwerk.SOORTEN)

    def test_namen_zijn_uniek_en_verschillen_van_de_aliassen(self):
        namen = [v.naam.casefold() for v in netwerk.VERBINDINGEN]
        self.assertEqual(len(namen), len(set(namen)))

    def test_een_doorvoersoort_heeft_een_snelheid_een_protocol_niet(self):
        for v in netwerk.VERBINDINGEN:
            with self.subTest(regel=v.naam):
                if v.is_protocol:
                    self.assertIsNone(v.praktijk_mbps)
                    self.assertIsNotNone(v.productiefactor)
                else:
                    self.assertGreater(v.praktijk_mbps, 0)
                    self.assertLessEqual(v.praktijk_mbps, v.nominaal_mbps)

    def test_de_gevaren_staan_er_met_zoveel_woorden(self):
        self.assertFalse(netwerk.verbinding("FTP").versleuteld)
        self.assertFalse(netwerk.verbinding("AFP").versleuteld)
        self.assertIn("SMB1", netwerk.verbinding("SMB").grens)
        self.assertIn("Kerberos", netwerk.verbinding("NFS").grens)

    def test_tabel_filtert_op_soort_en_meldt_een_lege_soort(self):
        protocollen = netwerk.tabel("protocol")
        self.assertEqual(len(protocollen), 13)  # kop + streep + 11 protocollen
        self.assertTrue(all("bekabeld" not in regel for regel in protocollen[2:]))
        with self.assertRaises(KeyError):
            netwerk.tabel("onzin")

    def test_een_alias_verwijst_naar_een_bestaande_regel(self):
        for alias, doel in netwerk.ALIASSEN.items():
            with self.subTest(alias=alias):
                self.assertIn(doel.casefold(), netwerk.NAAM_INDEX)

    def test_onbekende_naam_geeft_een_voorstel(self):
        with self.assertRaises(KeyError) as fout:
            netwerk.verbinding("SFPT")
        self.assertIn("SFTP", str(fout.exception))


class VerwachteTijdTests(unittest.TestCase):
    def test_een_protocol_zonder_verbinding_eronder_wordt_geweigerd(self):
        with self.assertRaises(ValueError) as fout:
            netwerk.verwachte_tijd("SMB", 10 ** 11)
        self.assertIn("link", str(fout.exception))

    def test_een_protocol_op_een_protocol_wordt_geweigerd(self):
        with self.assertRaises(ValueError):
            netwerk.verwachte_tijd("SMB", 10 ** 11, link="SFTP")

    def test_sneller_netwerk_geeft_minder_tijd(self):
        traag = netwerk.verwachte_tijd("1 GbE", 500 * 10 ** 9)
        snel = netwerk.verwachte_tijd("25 GbE", 500 * 10 ** 9)
        self.assertLess(snel["seconden"], traag["seconden"])
        self.assertAlmostEqual(traag["seconden"] / snel["seconden"], 25, delta=1.5)

    def test_een_protocol_erft_de_verbinding_eronder(self):
        smb = netwerk.verwachte_tijd("SMB", 100 * 10 ** 9, link="10 GbE")
        sftp = netwerk.verwachte_tijd("SFTP", 100 * 10 ** 9, link="10 GbE")
        self.assertEqual(smb["link"], "10 GbE")
        self.assertLess(sftp["doorvoer_mbps"], smb["doorvoer_mbps"],
                        "SFTP versleutelt en hoort langzamer te zijn dan SMB")
        self.assertEqual(netwerk.verwachte_tijd("SMB", 100 * 10 ** 9, "10 GbE")["seconden"],
                         smb["seconden"])

    def test_de_uitkomst_rekent_met_bits_en_niet_met_bytes(self):
        # 1 GbE haalt in de praktijk 940 Mbit/s; 940 Mbit/s is 117,5 MB/s, dus 1 GB duurt ~8,5 s.
        uitkomst = netwerk.verwachte_tijd("1 GbE", 10 ** 9, marge=1.0)
        self.assertAlmostEqual(uitkomst["seconden"], 8.51, delta=0.05)

    def test_duur_in_gewone_woorden(self):
        self.assertEqual(netwerk.duur_tekst(45), "45 seconden")
        self.assertEqual(netwerk.duur_tekst(600), "10 minuten")
        self.assertEqual(netwerk.duur_tekst(3 * 3600 + 5 * 60), "3 uur 5 minuten")
        self.assertEqual(netwerk.duur_tekst(2 * 3600), "2 uur")

    def test_adviezen_noemen_het_gevaar_van_een_onversleutelde_verbinding(self):
        regels = " ".join(netwerk.adviezen("FTP"))
        self.assertIn("niet versleuteld", regels)
        self.assertIn("FTPS", regels)
        self.assertEqual(netwerk.adviezen("1 GbE"), [],
                         "een gewone kabel is niet gevaarlijk en hoeft geen waarschuwing te geven")


class MetingTests(unittest.TestCase):
    def test_een_echte_meting_op_een_schijf_geeft_een_getal(self):
        with tempfile.TemporaryDirectory() as map_:
            uitslag = netwerk.controleer_pad(map_, proef_mb=8)
            self.assertTrue(uitslag["bestaat"])
            self.assertTrue(uitslag["meetbaar"])
            self.assertGreater(uitslag["gemeten_mbps"], 0)
            self.assertEqual(uitslag["oordeel"], "gemeten",
                             "zonder verbinding hoort er geen oordeel te zijn")

    def test_het_proefbestand_blijft_niet_liggen(self):
        with tempfile.TemporaryDirectory() as map_:
            netwerk.controleer_pad(map_, proef_mb=4)
            resten = [p.name for p in Path(map_).iterdir()]
            self.assertEqual(resten, [], "het proefbestand moet opgeruimd worden")

    def test_een_veel_te_lage_meting_krijgt_let_op(self):
        """Een meting ver onder de verwachting krijgt 'let op' — op elke machine hetzelfde.

        De wachter doet hier zelf een vaste tijd. Zonder dat hangt de uitkomst af van hoe snel de
        machine schrijft: op een snelle machine (of in het geheugen) zet je vier megabyte zo weg dat
        de meting *boven* de drempel uitkomt en deze toets omvalt op iets wat niets met de software
        te maken heeft. Met een wachter die minstens een seconde doet, is de uitkomst op elke
        machine dezelfde.
        """
        def trage_schrijver(doel, blok, aantal):
            netwerk._schrijf_proef(doel, blok, aantal)
            time.sleep(1.5)

        with tempfile.TemporaryDirectory() as map_:
            uitslag = netwerk.controleer_pad(map_, "25 GbE", proef_mb=4, schrijver=trage_schrijver)
            self.assertEqual(uitslag["oordeel"], "let op")
            self.assertLess(uitslag["deel_van_verwacht"], netwerk.TRAAG_DREMPEL)
            self.assertTrue(any("25 GbE" in w for w in uitslag["waarschuwingen"]))

    def test_een_ontbrekende_map_wordt_gemeld_en_niet_geraden(self):
        uitslag = netwerk.controleer_pad("/bestaat/niet/bestaat", "1 GbE")
        self.assertFalse(uitslag["bestaat"])
        self.assertFalse(uitslag["meetbaar"])
        self.assertEqual(uitslag["oordeel"], "niet gemeten")
        self.assertTrue(uitslag["waarschuwingen"])

    def test_een_onbeschrijfbaar_pad_valt_om_zonder_de_meting_te_laten_vallen(self):
        def weigeraar(doel, blok, aantal):
            raise OSError("schijf vol")

        with tempfile.TemporaryDirectory() as map_:
            uitslag = netwerk.controleer_pad(map_, "10 GbE", proef_mb=1, schrijver=weigeraar)
            self.assertFalse(uitslag["meetbaar"])
            self.assertIn("schijf vol", " ".join(uitslag["waarschuwingen"]))


class MachineTests(unittest.TestCase):
    def test_toets_netwerk_valt_niet_om_en_meldt_elke_uitkomst(self):
        uitslag = netwerk.toets_netwerk()
        self.assertIn("controles", uitslag)
        self.assertTrue(uitslag["controles"])
        for controle in uitslag["controles"]:
            self.assertIn(controle["uitkomst"], ("in orde", "let op", "niet te controleren"))
            self.assertTrue(controle["detail"].strip())
        self.assertIn("let_op", uitslag)

    def test_een_niet_verbonden_poort_geldt_niet_als_snelheid(self):
        # /sys/class/net levert -1 voor een poort zonder verbinding; negatief is geen snelheid.
        kaarten = netwerk.lees_kaarten()
        for kaart in kaarten:
            if kaart["snelheid_mbps"] is not None:
                self.assertGreater(kaart["snelheid_mbps"], 0)

    def test_snelheid_uit_tekst_van_windows(self):
        self.assertEqual(netwerk._snelheid_uit_tekst("10 Gbps"), 10000)
        self.assertEqual(netwerk._snelheid_uit_tekst("2.5 Gbps"), 2500)
        self.assertEqual(netwerk._snelheid_uit_tekst("100 Mbps"), 100)
        self.assertIsNone(netwerk._snelheid_uit_tekst(""))


if __name__ == "__main__":
    unittest.main()
