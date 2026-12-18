"""Tests voor groep DE (3000-boek 2121-2140): besmetting en scan.

Deze tests werken op echte bestanden in een tijdelijke map (``tempfile``) en op
bestandslijsten met echte eerste bytes, niet op namaak. De kern van de module is dat
ze naar de extensie én naar de eerste bytes kijkt: een .mp4 die met een programma
begint, moet opvallen. Waar een scanner nodig is, wordt een kleine testscanner
meegegeven; zonder scanner hoort de module eerlijk te zeggen dat ze geen oordeel heeft.
"""
from __future__ import annotations

import json
import tempfile
import unittest
from pathlib import Path

from inname import besmetting_scan as bs

# Echte beginbytes van bekende bestandstypen, kort maar kenmerkend.
JPEG = b"\xff\xd8\xff\xe0\x00\x10JFIF\x00\x01"
PNG = b"\x89PNG\r\n\x1a\n\x00\x00\x00\rIHDR"
MP4 = b"\x00\x00\x00\x18ftypmp42\x00\x00\x00\x00"
WAV = b"RIFF\x24\x00\x00\x00WAVEfmt "
MZ = b"MZ\x90\x00\x03\x00\x00\x00\x04\x00\x00\x00"
SCRIPT = b"#!/bin/sh\necho hallo\n"


def _bestand(naam: str, koppen: bytes) -> dict:
    """Eén ingang voor de bestandslijst, zoals :func:`verzamel_bestanden` die maakt."""
    return {"naam": naam, "eerste_bytes": koppen}


class ScannenTest(unittest.TestCase):
    """2121, 2124, 2137, 2138 - de kaart, een externe schijf en een netwerkshare scannen."""

    def test_kaart_schoon_bij_echte_media(self) -> None:
        uit = bs.scan_kaart_voor_inname([_bestand("clip.mp4", MP4),
                                         _bestand("foto.jpg", JPEG)])
        self.assertEqual(uit["status"], "schoon")
        self.assertEqual(uit["nummer"], 2121)
        self.assertEqual(uit["reden"], "")

    def test_kaart_verdacht_bij_onbekende_extensie(self) -> None:
        uit = bs.scan_kaart_voor_inname([_bestand("setup.exe", MZ),
                                         _bestand("clip.mp4", MP4)])
        self.assertEqual(uit["status"], "verdacht")
        self.assertTrue(any(v["naam"] == "setup.exe" for v in uit["verdachte"]))

    def test_kaart_verdacht_bij_vermomd_bestand(self) -> None:
        # Een .mp4 die met een programma begint: de inhoud past niet bij de naam.
        uit = bs.scan_kaart_voor_inname([_bestand("clip.mp4", MZ)])
        self.assertEqual(uit["status"], "verdacht")
        self.assertEqual(uit["verdachte"][0]["soort"], "misleidende_inhoud")

    def test_lege_lijst_is_leeg(self) -> None:
        uit = bs.scan_kaart_voor_inname([])
        self.assertEqual(uit["status"], "leeg")

    def test_externe_schijf_noemt_de_schijf(self) -> None:
        schoon = bs.scan_externe_schijf([_bestand("a.jpg", JPEG)], schijf="SSD-1")
        self.assertEqual(schoon["status"], "schoon")
        self.assertEqual(schoon["schijf"], "SSD-1")
        self.assertIn("bron: SSD-1", schoon["bewijs"])
        fout = bs.scan_externe_schijf([_bestand("a.exe", MZ)], schijf="SSD-1")
        self.assertEqual(fout["status"], "verdacht")

    def test_netwerkbron_scannen(self) -> None:
        uit = bs.netwerkbron_scannen([_bestand("clip.mov", MP4)], herkomst="share-02")
        self.assertEqual(uit["status"], "schoon")
        self.assertEqual(uit["herkomst"], "share-02")

    def test_handmatige_scan_hergebruikt_de_controle(self) -> None:
        uit = bs.handmatige_scan_starten([_bestand("foto.jpg", JPEG)], bron="kaart-A")
        self.assertEqual(uit["status"], "schoon")
        self.assertIn("handmatige scan van kaart-A", uit["bewijs"])

    def test_verzamel_bestanden_leest_echte_map(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            map_ = Path(tmp)
            (map_ / "clip.mp4").write_bytes(MP4)
            (map_ / "foto.jpg").write_bytes(JPEG)
            lijst = bs.verzamel_bestanden(map_)
            namen = {b["naam"] for b in lijst}
            self.assertEqual(namen, {"clip.mp4", "foto.jpg"})
            # Via de echte map ook echt schoon te noemen.
            self.assertEqual(bs.scan_kaart_voor_inname(lijst)["status"], "schoon")

    def test_verzamel_bestanden_weigert_onbestaande_map(self) -> None:
        with self.assertRaises(bs.BesmettingScanError):
            bs.verzamel_bestanden(Path(tempfile.gettempdir()) / "irisbox-bestaat-niet-xyz")


class VirusscanTest(unittest.TestCase):
    """2122 - de virusscan met en zonder scanner."""

    def test_zonder_scanner_geen_oordeel(self) -> None:
        uit = bs.virusscan_na_inname([_bestand("clip.mp4", MP4)])
        self.assertEqual(uit["status"], "geen_scanner")
        self.assertTrue(uit["reden"])  # er valt iets te melden

    def test_met_scanner_besmet(self) -> None:
        def scanner(naam, koppen):
            return naam.endswith(".exe")

        uit = bs.virusscan_na_inname([_bestand("clip.mp4", MP4),
                                      _bestand("virus.exe", MZ)], scanner=scanner)
        self.assertEqual(uit["status"], "besmet")
        self.assertEqual(uit["besmet"], ["virus.exe"])

    def test_met_scanner_schoon(self) -> None:
        uit = bs.virusscan_na_inname([_bestand("clip.mp4", MP4)], scanner=lambda n, k: False)
        self.assertEqual(uit["status"], "schoon")
        self.assertEqual(uit["besmet"], [])

    def test_scannerfout_wordt_gemeld(self) -> None:
        def kapotte_scanner(naam, koppen):
            raise RuntimeError("scanner stuk")

        uit = bs.virusscan_na_inname([_bestand("clip.mp4", MP4)], scanner=kapotte_scanner)
        self.assertEqual(uit["status"], "scannerfout")


class MeldenEnLoggenTest(unittest.TestCase):
    """2123, 2129, 2135, 2136 - melden, loggen en het bewijsstuk."""

    def test_besmetting_melden_stopt_de_inname(self) -> None:
        uit = bs.besmetting_melden({"bestand": "virus.exe", "soort": "malware"})
        self.assertEqual(uit["status"], "gemeld")
        self.assertEqual(uit["actie"], "inname_gestopt")
        self.assertIn("virus.exe", uit["melding"])

    def test_geen_bedreiging_lege_reden(self) -> None:
        uit = bs.besmetting_melden(None)
        self.assertEqual(uit["status"], "geen_bedreiging")
        self.assertEqual(uit["reden"], "")

    def test_scanresultaat_wordt_ook_schoon_gelogd(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            log = Path(tmp) / "scan.jsonl"
            uitslag = bs.scan_kaart_voor_inname([_bestand("foto.jpg", JPEG)])
            bs.scanresultaat_loggen(uitslag, log_pad=log)
            regels = bs._lees_regels(log)
            self.assertEqual(len(regels), 1)
            self.assertEqual(regels[0]["status"], "schoon")
            self.assertEqual(regels[0]["gebeurtenis"], "scanresultaat")

    def test_melding_naar_beheerder_stelt_op(self) -> None:
        uit = bs.melding_naar_beheerder({"bestand": "x.exe", "soort": "trojan"},
                                        beheerder="IT", kanaal="mail")
        self.assertEqual(uit["status"], "opgesteld")
        self.assertIn("x.exe", uit["bericht"])
        self.assertEqual(uit["kanaal"], "mail")

    def test_scanbewijs_bij_schone_levering(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            bewijsmap = Path(tmp) / "bewijs"
            uitslag = bs.scan_kaart_voor_inname([_bestand("foto.jpg", JPEG)])
            uit = bs.scanbewijs_in_levering(uitslag, bewijs_map=bewijsmap, levering="klus-01")
            self.assertEqual(uit["status"], "toegevoegd")
            pad = Path(uit["verklaring_pad"])
            self.assertTrue(pad.is_file())
            inhoud = json.loads(pad.read_text(encoding="utf-8"))
            self.assertEqual(inhoud["levering"], "klus-01")

    def test_scanbewijs_geweigerd_bij_verdachte_levering(self) -> None:
        uitslag = bs.scan_kaart_voor_inname([_bestand("setup.exe", MZ)])
        with tempfile.TemporaryDirectory() as tmp:
            uit = bs.scanbewijs_in_levering(uitslag, bewijs_map=Path(tmp) / "bewijs")
        self.assertEqual(uit["status"], "geweigerd")


class OpbergenTest(unittest.TestCase):
    """2127, 2128 - quarantaine en isoleren met echte bestanden."""

    def test_quarantaine_verplaatst_echte_bestanden(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            bron = Path(tmp) / "kaart"
            bron.mkdir()
            besmet = bron / "virus.exe"
            besmet.write_bytes(MZ)
            quar = Path(tmp) / "quarantaine"
            uit = bs.quarantaine_bij_besmetting([besmet], quar)
            self.assertEqual(uit["status"], "in_quarantaine")
            self.assertFalse(besmet.exists())
            self.assertTrue((quar / "virus.exe").is_file())
            self.assertEqual(uit["verplaatst"][0]["naar"],
                             (quar / "virus.exe").as_posix())

    def test_quarantaine_meldt_ontbrekend_pad(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            uit = bs.quarantaine_bij_besmetting([Path(tmp) / "weg.bin"],
                                                Path(tmp) / "quarantaine")
            self.assertEqual(uit["status"], "in_quarantaine")
            self.assertEqual(len(uit["ontbreekt"]), 1)
            self.assertTrue(uit["reden"])

    def test_quarantaine_zonder_paden(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            uit = bs.quarantaine_bij_besmetting([], Path(tmp) / "quarantaine")
            self.assertEqual(uit["status"], "niets_in_quarantaine")

    def test_isoleren_met_notitie(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            bron = Path(tmp) / "kaart"
            bron.mkdir()
            verdacht = bron / "raar.dat"
            verdacht.write_bytes(b"\x00\x01\x02")
            isoleer = Path(tmp) / "isoleren"
            notitie = Path(tmp) / "beoordeling.jsonl"
            uit = bs.verdachte_bestanden_isoleren([verdacht], isoleer,
                                                  notitie_pad=notitie)
            self.assertEqual(uit["status"], "geisoleerd")
            self.assertTrue((isoleer / "raar.dat").is_file())
            regels = bs._lees_regels(notitie)
            self.assertEqual(regels[0]["gebeurtenis"], "geisoleerd")


class WerenEnBeperkenTest(unittest.TestCase):
    """2125, 2131, 2132, 2133, 2134 - weren, beperken en detecteren."""

    def test_usb_laat_alleen_goedgekeurde_apparaten_toe(self) -> None:
        uit = bs.usb_poorten_beperken(
            [{"naam": "eigen-stick", "id": "usb-01"},
             {"naam": "vreemde-stick", "id": "usb-99"},
             {"naam": "zonder-id"}],
            goedgekeurde_ids={"usb-01"})
        self.assertEqual(uit["status"], "geweigerd")
        self.assertIn("eigen-stick", uit["toegelaten"])
        self.assertIn("vreemde-stick", uit["geweigerd"])
        self.assertIn("zonder-id", uit["onbekend"])

    def test_usb_alles_goedgekeurd(self) -> None:
        uit = bs.usb_poorten_beperken([{"naam": "stick", "id": "usb-01"}],
                                      goedgekeurde_ids={"usb-01"})
        self.assertEqual(uit["status"], "alles_toegestaan")
        self.assertEqual(uit["reden"], "")

    def test_onbekende_extensies_markeren(self) -> None:
        uit = bs.onbekende_extensies_weren([_bestand("foto.jpg", JPEG),
                                            _bestand("notes.txt", b"hoi")])
        self.assertEqual(uit["status"], "gemarkeerd")
        self.assertEqual(uit["gemarkeerd"][0]["naam"], "notes.txt")
        self.assertEqual(uit["gemarkeerd"][0]["extensie"], ".txt")

    def test_onbekende_extensies_niets_te_melden(self) -> None:
        uit = bs.onbekende_extensies_weren([_bestand("foto.jpg", JPEG)])
        self.assertEqual(uit["status"], "alles_bekend")
        self.assertEqual(uit["reden"], "")

    def test_autorun_wordt_gevonden(self) -> None:
        uit = bs.autorun_uitschakelen([_bestand("autorun.inf", b"[autorun]"),
                                       _bestand("foto.jpg", JPEG)])
        self.assertEqual(uit["status"], "autorun_gevonden")

    def test_autorun_afwezig(self) -> None:
        uit = bs.autorun_uitschakelen([_bestand("foto.jpg", JPEG)])
        self.assertEqual(uit["status"], "uitgeschakeld")
        self.assertEqual(uit["reden"], "")

    def test_script_in_mediabestand(self) -> None:
        uit = bs.script_in_bestand_detekteren([_bestand("clip.mp4", SCRIPT),
                                               _bestand("foto.jpg", JPEG)])
        self.assertEqual(uit["status"], "waarschuwing")
        self.assertEqual(uit["verdachte"][0]["naam"], "clip.mp4")
        self.assertEqual(uit["verdachte"][0]["soort"], "script")

    def test_script_niet_in_echte_media(self) -> None:
        uit = bs.script_in_bestand_detekteren([_bestand("clip.mp4", MP4)])
        self.assertEqual(uit["status"], "schoon")

    def test_scanvoorkeur_per_bron(self) -> None:
        uit = bs.scanvoorkeur_per_bron("share-01", instelling={"share-01": "licht"})
        self.assertEqual(uit["status"], "ingesteld")
        self.assertEqual(uit["stand"], "licht")
        self.assertEqual(uit["herkomst"], "instelling")
        standaard = bs.scanvoorkeur_per_bron("kaart-A")
        self.assertEqual(standaard["stand"], "streng")

    def test_scanvoorkeur_ongeldig_en_leeg(self) -> None:
        fout = bs.scanvoorkeur_per_bron("kaart-A", instelling={"kaart-A": "extra"})
        self.assertEqual(fout["status"], "ongeldig")
        leeg = bs.scanvoorkeur_per_bron("")
        self.assertEqual(leeg["status"], "onbekend")


class TimingEnGeschiedenisTest(unittest.TestCase):
    """2126, 2130, 2139 - automatisch scannen, vrije rekenkracht en de geschiedenis."""

    def test_automatisch_scannen_na_inname(self) -> None:
        self.assertEqual(bs.automatisch_scannen_na_inname(gekopieerd=True)["status"],
                         "gestart")
        self.assertEqual(bs.automatisch_scannen_na_inname(gekopieerd=False)["status"],
                         "wacht")
        self.assertEqual(
            bs.automatisch_scannen_na_inname(gekopieerd=True, achtergrond=False)["status"],
            "niet_gestart")

    def test_scannen_zonder_vertraging(self) -> None:
        vol = bs.scannen_zonder_vertraging(aantal_kernen=4, kernen_bezet=4)
        self.assertEqual(vol["status"], "wacht")
        vrij = bs.scannen_zonder_vertraging(aantal_kernen=8, kernen_bezet=2)
        self.assertEqual(vrij["status"], "kan_parallel")
        self.assertGreater(vrij["advies_scandraden"], 0)

    def test_scangeschiedenis(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            log = Path(tmp) / "scan.jsonl"
            bs.scanresultaat_loggen(bs.scan_kaart_voor_inname(
                [_bestand("foto.jpg", JPEG)]), log_pad=log)
            bs.scanresultaat_loggen(bs.scan_externe_schijf(
                [_bestand("clip.mp4", MP4)], schijf="SSD-1"), log_pad=log)
            geschiedenis = bs.scangeschiedenis_bekijken(log_pad=log)
            self.assertEqual(geschiedenis["status"], "gevonden")
            self.assertEqual(len(geschiedenis["scans"]), 2)
            enkel = bs.scangeschiedenis_bekijken(log_pad=log, bron="SSD-1")
            self.assertEqual(len(enkel["scans"]), 1)

    def test_scangeschiedenis_leeg(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            uit = bs.scangeschiedenis_bekijken(log_pad=Path(tmp) / "leeg.jsonl")
        self.assertEqual(uit["status"], "geen_geschiedenis")
        self.assertEqual(uit["reden"], "")


class EigenRegelsTest(unittest.TestCase):
    """2140 - eigen scanregels toevoegen en toepassen."""

    def test_eigen_regels_toevoegen_en_bewaren(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            pad = Path(tmp) / "regels.json"
            uit = bs.eigen_scanregels_toevoegen(
                [{"patroon": "geheim", "reden": "niet voor deze klus"}], regels_pad=pad)
            self.assertEqual(uit["status"], "toegevoegd")
            bewaard = json.loads(pad.read_text(encoding="utf-8"))
            self.assertEqual(bewaard[0]["patroon"], "geheim")

    def test_eigen_regels_zonder_geldige_regels(self) -> None:
        uit = bs.eigen_scanregels_toevoegen([{"patroon": "  "}])
        self.assertEqual(uit["status"], "geen_regels")
        self.assertEqual(uit["reden"], "")

    def test_eigen_regels_toepassen(self) -> None:
        regels = [{"patroon": "geheim", "reden": "niet toegestaan"}]
        uit = bs.pas_eigen_regels_toe(
            [_bestand("scène-geheim.mp4", MP4), _bestand("clip.mp4", MP4)], regels)
        self.assertEqual(uit["status"], "geweigerd")
        self.assertEqual(uit["geweigerd"][0]["naam"], "scène-geheim.mp4")

    def test_eigen_regels_niets_geweigerd(self) -> None:
        uit = bs.pas_eigen_regels_toe([_bestand("clip.mp4", MP4)],
                                      [{"patroon": "geheim", "reden": "x"}])
        self.assertEqual(uit["status"], "toegestaan")
        self.assertEqual(uit["reden"], "")


class VormEnDekkingTest(unittest.TestCase):
    """De vaste vorm en de dekking van alle twintig opties."""

    def test_twintig_opties_2121_tot_2140(self) -> None:
        nummers = [n for n, _t, _f in bs.OPTIES]
        self.assertEqual(nummers, list(range(2121, 2141)))

    def test_elke_optie_wijst_naar_een_bestaande_functie(self) -> None:
        for nummer, _titel, functie in bs.OPTIES:
            with self.subTest(optie=nummer):
                self.assertTrue(callable(getattr(bs, functie)))

    def test_elke_uitkomst_heeft_de_vaste_velden(self) -> None:
        uitslagen = [
            bs.scan_kaart_voor_inname([_bestand("foto.jpg", JPEG)]),
            bs.virusscan_na_inname([_bestand("foto.jpg", JPEG)]),
            bs.besmetting_melden(None),
            bs.usb_poorten_beperken([]),
            bs.onbekende_extensies_weren([_bestand("foto.jpg", JPEG)]),
            bs.autorun_uitschakelen([]),
        ]
        for uit in uitslagen:
            with self.subTest(nummer=uit.get("nummer")):
                self.assertIn("nummer", uit)
                self.assertIn("status", uit)
                self.assertIsInstance(uit["bewijs"], list)
                self.assertIn("reden", uit)
                self.assertIsInstance(uit["reden"], str)

    def test_geen_emoji_of_lange_streepjes_in_de_module(self) -> None:
        bron = Path(bs.__file__).read_text(encoding="utf-8")
        for teken in bron:
            self.assertLess(ord(teken), 0x2500, f"onverwacht teken: {teken!r}")
        self.assertNotIn("\u2014", bron)  # geen kastlijntje
        self.assertNotIn("\u2013", bron)  # geen half kastlijntje

    def test_beschrijf_noemt_de_twintig_opties(self) -> None:
        tekst = bs.beschrijf()
        for nummer, _t, _f in bs.OPTIES:
            self.assertIn(str(nummer), tekst)


if __name__ == "__main__":
    unittest.main()
