"""Tests voor groep AQ (500-boek 821-840): snelle overdracht en doorvoer.

Er wordt met echte, tijdelijke bestanden in een ``tempfile``-mapje gewerkt: er wordt
werkelijk gekopieerd, hernoemd, verzet en een controlesom berekend. Zo wordt bewezen
dat elke functie echt naar het materiaal kijkt en niets gokt. Per functie staat zowel
een goed geval als een ontbrekend geval (geen doorvoer, geen bestand, lege kaart).
"""
from __future__ import annotations

import tempfile
import unittest
from pathlib import Path
from unittest import mock

from inname import doorvoer_snelheid as d
from inname.doorvoer_snelheid import (
    NOG_NA_TE_GAAN,
    OPTIES,
    DoorvoerFout,
    achtergrond_kopieren,
    automatische_naamgeving,
    doorvoer_met_prioriteit,
    herstart_na_onderbreking,
    herstel_van_netwerkval,
    kopieer_met_controle,
    meerdere_doelen,
    netwerkversnelling,
    rapport_van_doorvoer,
    ruimte_reserveren,
    snelheid_bewaken,
    snelheid_op_afstand,
    snelle_kaartuitlezing,
    snelle_proxy,
    tussenopslag,
    vooraf_scannen,
    voorbereiden_voor_montage,
    voorrang_aan_spoed,
    voortgang_op_afstand,
    wachtrij,
)


class SnelleKaartuitlezingTest(unittest.TestCase):
    def test_lezers_samen_zijn_sneller_dan_een(self) -> None:
        uit = snelle_kaartuitlezing(100 * 1024 * 1024,
                                    [{"naam": "lezer1", "mbps": 100},
                                     {"naam": "lezer2", "mbps": 100}])
        self.assertEqual(uit["status"], "gevonden")
        self.assertEqual(uit["gezamenlijke_mbps"], 200.0)
        self.assertLess(uit["parallel_seconden"], uit["beste_enkele_lezer_seconden"])
        self.assertGreater(uit["winst_seconden"], 0)

    def test_ontbrekende_doorvoer_geeft_geen_verzonnen_tijd(self) -> None:
        uit = snelle_kaartuitlezing(1024, [{"naam": "lezer1", "mbps": None}])
        self.assertEqual(uit["status"], "niet vast te stellen")
        self.assertTrue(uit["bewijs"])

    def test_geen_lezers_is_niet_vast_te_stellen(self) -> None:
        self.assertEqual(snelle_kaartuitlezing(1024, [])["status"], "niet vast te stellen")


class KopieerMetControleTest(unittest.TestCase):
    def test_kopieert_en_controleert_met_controlesom(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            bron = Path(tmp) / "kaart"
            bron.mkdir()
            (bron / "clip.mov").write_bytes(b"beeld" * 100)
            uit = kopieer_met_controle(bron, Path(tmp) / "doel")
            self.assertEqual(uit["status"], "gecontroleerd")
            self.assertEqual(uit["afwijkend"], [])
            self.assertTrue((Path(tmp) / "doel" / "clip.mov").is_file())
            self.assertTrue(uit["koppels"][0]["gelijk"])

    def test_afwijkende_kopie_wordt_afgekeurd(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            bron = Path(tmp) / "kaart"
            bron.mkdir()
            (bron / "clip.mov").write_bytes(b"beeld" * 100)
            with mock.patch.object(d.shutil, "copyfile",
                                   side_effect=lambda s, dst: Path(dst).write_bytes(b"half")):
                uit = kopieer_met_controle(bron, Path(tmp) / "doel")
            self.assertEqual(uit["status"], "afwijkend")
            self.assertEqual(uit["afwijkend"], ["clip.mov"])

    def test_leeg_is_niet_vast_te_stellen(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            self.assertEqual(kopieer_met_controle(Path(tmp) / "leeg", Path(tmp) / "doel")["status"],
                             "niet vast te stellen")


class VoorrangAanSpoedTest(unittest.TestCase):
    def test_spoed_gaat_voor(self) -> None:
        uit = voorrang_aan_spoed([{"naam": "gewoon", "spoed": False},
                                  {"naam": "haast", "spoed": True}])
        self.assertEqual(uit["status"], "geordend")
        self.assertEqual(uit["volgorde"], ["haast", "gewoon"])

    def test_zonder_spoed_blijft_de_volgorde(self) -> None:
        uit = voorrang_aan_spoed([{"naam": "a", "spoed": False},
                                  {"naam": "b", "spoed": False}])
        self.assertEqual(uit["status"], "geen spoed")
        self.assertEqual(uit["volgorde"], ["a", "b"])

    def test_leeg_is_niet_vast_te_stellen(self) -> None:
        self.assertEqual(voorrang_aan_spoed([])["status"], "niet vast te stellen")


class AchtergrondKopierenTest(unittest.TestCase):
    def test_kopieert_op_de_achtergrond_en_laat_de_taak_starten(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            bron = Path(tmp) / "clip.mov"
            bron.write_bytes(b"beeld" * 500)
            gedraaid = {"ja": False}

            def volgende_taak():
                gedraaid["ja"] = True
                return "klaar"

            uit = achtergrond_kopieren(bron, Path(tmp) / "doel" / "clip.mov",
                                       volgende_taak=volgende_taak)
            self.assertEqual(uit["status"], "voltooid")
            self.assertTrue(gedraaid["ja"])
            self.assertEqual(uit["bytes"], bron.stat().st_size)
            self.assertTrue((Path(tmp) / "doel" / "clip.mov").is_file())

    def test_ontbrekend_bronbestand_is_niet_vast_te_stellen(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            uit = achtergrond_kopieren(Path(tmp) / "bestaat-niet.mov", Path(tmp) / "doel.mov")
            self.assertEqual(uit["status"], "niet vast te stellen")


class HerstartNaOnderbrekingTest(unittest.TestCase):
    def test_hervat_het_restwerk_na_een_onderbreking(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            bron = Path(tmp) / "kaart"
            bron.mkdir()
            (bron / "clip001.mov").write_bytes(b"a" * 1000)
            (bron / "clip002.mov").write_bytes(b"b" * 2000)
            tussen = Path(tmp) / "tussen"
            tussen.mkdir()
            (tussen / "clip001.mov").write_bytes(b"a" * 1000)   # volledig gelijk
            (tussen / "clip002.mov").write_bytes(b"b" * 500)    # onvolledig
            uit = herstart_na_onderbreking(bron, tussen, doorvoer_mbps=100)
            self.assertEqual(uit["status"], "te hervatten")
            self.assertEqual(uit["klaar"], ["clip001.mov"])
            self.assertIn("clip002.mov", uit["rest"])
            self.assertEqual(uit["hervatpunt"], "clip002.mov")
            self.assertIsNotNone(uit["seconden"])

    def test_beschadigde_kopie_telt_als_nog_te_doen(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            bron = Path(tmp) / "kaart"
            bron.mkdir()
            (bron / "clip001.mov").write_bytes(b"a" * 1000)
            tussen = Path(tmp) / "tussen"
            tussen.mkdir()
            (tussen / "clip001.mov").write_bytes(b"z" * 1000)   # even groot, andere inhoud
            uit = herstart_na_onderbreking(bron, tussen, doorvoer_mbps=100)
            self.assertEqual(uit["beschadigd"], ["clip001.mov"])
            self.assertIn("clip001.mov", uit["rest"])

    def test_geen_kaartmap_is_niet_vast_te_stellen(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            uit = herstart_na_onderbreking(Path(tmp) / "geen-kaart", Path(tmp) / "tussen",
                                           doorvoer_mbps=100)
            self.assertEqual(uit["status"], "niet vast te stellen")


class SnelleProxyTest(unittest.TestCase):
    def test_legt_de_proxy_opdracht_vast(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            bron = Path(tmp) / "kaart"
            bron.mkdir()
            (bron / "clip.mov").write_bytes(b"x" * 4000)
            uit = snelle_proxy(bron, schaal=0.25, opdracht_pad=Path(tmp) / "proxy.json")
            self.assertEqual(uit["status"], "opdracht")
            self.assertTrue(uit["encoder_nodig"])
            self.assertEqual(uit["doelen"][0]["proxy_bytes"], 1000)
            self.assertTrue((Path(tmp) / "proxy.json").is_file())

    def test_ongeldige_schaal_wordt_geweigerd(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            bron = Path(tmp) / "kaart"
            bron.mkdir()
            (bron / "clip.mov").write_bytes(b"x" * 10)
            with self.assertRaises(DoorvoerFout):
                snelle_proxy(bron, schaal=2.0)

    def test_leeg_is_niet_vast_te_stellen(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            self.assertEqual(snelle_proxy(Path(tmp) / "leeg")["status"], "niet vast te stellen")


class SnelheidBewakenTest(unittest.TestCase):
    def test_meldt_een_terugval(self) -> None:
        uit = snelheid_bewaken([{"tijd": 0, "mbps": 100}, {"tijd": 10, "mbps": 30}])
        self.assertEqual(uit["status"], "terugval")
        self.assertEqual(len(uit["terugval"]), 1)

    def test_stabiel_bij_gelijke_snelheid(self) -> None:
        uit = snelheid_bewaken([{"tijd": 0, "mbps": 100}, {"tijd": 10, "mbps": 95}])
        self.assertEqual(uit["status"], "stabiel")

    def test_te_weinig_metingen_is_niet_vast_te_stellen(self) -> None:
        self.assertEqual(snelheid_bewaken([{"tijd": 0, "mbps": 100}])["status"],
                         "niet vast te stellen")


class MeerdereDoelenTest(unittest.TestCase):
    def test_schrijft_gelijktijdig_naar_meerdere_doelen(self) -> None:
        uit = meerdere_doelen(100 * 1024 * 1024,
                              [{"naam": "A", "mbps": 100}, {"naam": "B", "mbps": 200}])
        self.assertEqual(uit["status"], "gevonden")
        # Langzaamste bestemming (A, 100 MB/s) bepaalt de gelijktijdige tijd.
        self.assertEqual(uit["gelijktijdig_seconden"],
                         max(r["seconden"] for r in uit["doelen"]))
        self.assertGreater(uit["winst_seconden"], 0)

    def test_ontbrekende_doorvoer_is_niet_vast_te_stellen(self) -> None:
        uit = meerdere_doelen(1024, [{"naam": "A", "mbps": None}])
        self.assertEqual(uit["status"], "niet vast te stellen")

    def test_geen_doelen_is_niet_vast_te_stellen(self) -> None:
        self.assertEqual(meerdere_doelen(1024, [])["status"], "niet vast te stellen")


class VoorafScannenTest(unittest.TestCase):
    def test_schone_kaart_wordt_zonder_fouten_gescand(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            bron = Path(tmp)
            (bron / "clip.mov").write_bytes(b"beeld" * 200)
            uit = vooraf_scannen(bron)
            self.assertEqual(uit["status"], "schoon")
            self.assertTrue(uit["bestanden"][0]["controlesom"])

    def test_leeg_bestand_wordt_verdacht(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            bron = Path(tmp)
            (bron / "leeg.mov").write_bytes(b"")
            uit = vooraf_scannen(bron)
            self.assertEqual(uit["status"], "fouten")
            self.assertEqual(uit["verdacht"][0]["bestand"], "leeg.mov")
            self.assertTrue(uit["verdacht"][0]["leeg"])

    def test_niets_te_scannen_is_niet_vast_te_stellen(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            self.assertEqual(vooraf_scannen(Path(tmp) / "leeg")["status"],
                             "niet vast te stellen")


class RuimteReserverenTest(unittest.TestCase):
    def test_bestaande_map_heeft_ruimte_voor_een_kleine_ingest(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            uit = ruimte_reserveren([str(tmp)], nodig_bytes=1024)
            self.assertEqual(uit["status"], "gereserveerd")
            self.assertTrue(uit["doelen"][0]["past"])
            self.assertIsNotNone(uit["doelen"][0]["vrij_bytes"])

    def test_onmogelijk_grote_ingest_past_niet(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            uit = ruimte_reserveren([str(tmp)], nodig_bytes=10 ** 18)
            self.assertEqual(uit["status"], "krappe ruimte")
            self.assertFalse(uit["doelen"][0]["past"])

    def test_geen_bestaande_map_is_niet_vast_te_stellen(self) -> None:
        uit = ruimte_reserveren(["/bestaat/niet/xyz"], nodig_bytes=1024)
        self.assertEqual(uit["status"], "niet vast te stellen")


class WachtrijTest(unittest.TestCase):
    def test_verdeelt_taken_over_werkplekken(self) -> None:
        uit = wachtrij([{"naam": "t1", "bytes": 100 * 1024 * 1024, "mbps": 100},
                        {"naam": "t2", "bytes": 100 * 1024 * 1024, "mbps": 100}],
                       gelijktijdig=2)
        self.assertEqual(uit["status"], "gepland")
        self.assertEqual(uit["gelijktijdig"], 2)
        self.assertEqual(len(uit["toewijzing"]), 2)

    def test_ontbrekende_doorvoer_is_niet_vast_te_stellen(self) -> None:
        uit = wachtrij([{"naam": "t1", "bytes": 1024, "mbps": None}])
        self.assertEqual(uit["status"], "niet vast te stellen")

    def test_geen_taken_is_niet_vast_te_stellen(self) -> None:
        self.assertEqual(wachtrij([])["status"], "niet vast te stellen")


class NetwerkversnellingTest(unittest.TestCase):
    def test_bundelen_van_twee_verbindingen_verdubbelt_de_snelheid(self) -> None:
        uit = netwerkversnelling(100 * 1024 * 1024,
                                 [{"naam": "v1", "mbps": 100}, {"naam": "v2", "mbps": 100}])
        self.assertEqual(uit["status"], "gevonden")
        self.assertEqual(uit["gebundelde_mbps"], 200.0)
        self.assertGreater(uit["winst_seconden"], 0)

    def test_ontbrekende_doorvoer_is_niet_vast_te_stellen(self) -> None:
        uit = netwerkversnelling(1024, [{"naam": "v1", "mbps": None}])
        self.assertEqual(uit["status"], "niet vast te stellen")


class SnelheidOpAfstandTest(unittest.TestCase):
    def test_verstuurt_alleen_wat_gewijzigd_is(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            bron = Path(tmp) / "kaart"
            spiegel = Path(tmp) / "spiegel"
            bron.mkdir()
            spiegel.mkdir()
            (bron / "gelijk.mov").write_bytes(b"a" * 1000)
            (spiegel / "gelijk.mov").write_bytes(b"a" * 1000)
            (bron / "nieuw.mov").write_bytes(b"b" * 2000)
            uit = snelheid_op_afstand(bron, spiegel, doorvoer_mbps=100)
            self.assertEqual(uit["gewijzigd"], ["nieuw.mov"])
            self.assertEqual(uit["te_versturen_bytes"], 2000)

    def test_gelijke_spiegel_verstuurt_niets(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            bron = Path(tmp) / "kaart"
            spiegel = Path(tmp) / "spiegel"
            bron.mkdir()
            spiegel.mkdir()
            (bron / "clip.mov").write_bytes(b"a" * 1000)
            (spiegel / "clip.mov").write_bytes(b"a" * 1000)
            uit = snelheid_op_afstand(bron, spiegel, doorvoer_mbps=100)
            self.assertEqual(uit["status"], "niet vast te stellen")
            self.assertEqual(uit["te_versturen_bytes"], 0)

    def test_geen_kaartmap_is_niet_vast_te_stellen(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            uit = snelheid_op_afstand(Path(tmp) / "geen", Path(tmp) / "spiegel",
                                      doorvoer_mbps=100)
            self.assertEqual(uit["status"], "niet vast te stellen")


class TussenopslagTest(unittest.TestCase):
    def test_montage_kan_eerder_beginnen_dan_het_einddoel_klaar_is(self) -> None:
        uit = tussenopslag(1000 * 1024 * 1024, tussen_mbps=1000, eind_mbps=100)
        self.assertEqual(uit["status"], "gepland")
        self.assertLess(uit["montage_na_seconden"], uit["einddoel_na_seconden"])

    def test_ontbrekende_doorvoer_is_niet_vast_te_stellen(self) -> None:
        uit = tussenopslag(1024, tussen_mbps=None, eind_mbps=100)
        self.assertEqual(uit["status"], "niet vast te stellen")


class DoorvoerMetPrioriteitTest(unittest.TestCase):
    def test_spoed_en_beeld_gaan_voor_archief(self) -> None:
        uit = doorvoer_met_prioriteit([{"naam": "arch", "soort": "archief"},
                                       {"naam": "haast", "soort": "spoed"},
                                       {"naam": "beeld", "soort": "beeld"}])
        self.assertEqual(uit["volgorde"], ["haast", "beeld", "arch"])

    def test_eigen_prioriteit_overschrijft_de_standaard(self) -> None:
        uit = doorvoer_met_prioriteit([{"naam": "a", "soort": "beeld"},
                                       {"naam": "b", "soort": "archief"}],
                                      prioriteit_per_soort={"archief": 0})
        self.assertEqual(uit["volgorde"], ["b", "a"])

    def test_leeg_is_niet_vast_te_stellen(self) -> None:
        self.assertEqual(doorvoer_met_prioriteit([])["status"], "niet vast te stellen")


class AutomatischeNaamgevingTest(unittest.TestCase):
    def test_hernoemt_het_bestand_op_de_schijf(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            ruw = Path(tmp) / "ruw.mov"
            ruw.write_bytes(b"beeld" * 100)
            uit = automatische_naamgeving([{"pad": str(ruw), "datum": "2024-06-01",
                                            "camera": "A001", "nummer": "0001"}],
                                          toepassen=True)
            self.assertEqual(uit["status"], "hernoemd")
            nieuw = Path(tmp) / "2024-06-01_A001_0001.mov"
            self.assertTrue(nieuw.is_file())
            self.assertFalse(ruw.is_file())

    def test_ontbrekend_veld_wordt_overgeslagen(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            ruw = Path(tmp) / "ruw.mov"
            ruw.write_bytes(b"x")
            uit = automatische_naamgeving([{"pad": str(ruw), "camera": "A001"}])
            self.assertEqual(uit["koppels"], [])
            self.assertEqual(uit["overgeslagen"][0]["pad"], str(ruw))
            self.assertTrue(ruw.is_file())

    def test_niets_op_te_geven_is_niet_vast_te_stellen(self) -> None:
        self.assertEqual(automatische_naamgeving([])["status"], "niet vast te stellen")


class VoortgangOpAfstandTest(unittest.TestCase):
    def test_berekent_het_percentage_over(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            bron = Path(tmp) / "kaart"
            tussen = Path(tmp) / "tussen"
            bron.mkdir()
            tussen.mkdir()
            (bron / "a.mov").write_bytes(b"a" * 1000)
            (bron / "b.mov").write_bytes(b"b" * 1000)
            (tussen / "a.mov").write_bytes(b"a" * 1000)
            uit = voortgang_op_afstand(bron, tussen)
            self.assertEqual(uit["percentage"], 50.0)
            self.assertEqual(uit["status"], "onderweg")

    def test_geen_kaartmap_is_niet_vast_te_stellen(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            self.assertEqual(voortgang_op_afstand(Path(tmp) / "geen", Path(tmp) / "tussen")["status"],
                             "niet vast te stellen")


class HerstelVanNetwerkvalTest(unittest.TestCase):
    def test_gewone_overdracht_in_een_poging(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            bron = Path(tmp) / "clip.mov"
            bron.write_bytes(b"beeld" * 200)
            uit = herstel_van_netwerkval(bron, Path(tmp) / "doel.mov")
            self.assertEqual(uit["status"], "overgedragen")
            self.assertEqual(uit["pogingen_gebruikt"], 1)

    def test_herstelt_zich_na_een_netwerkval(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            bron = Path(tmp) / "clip.mov"
            bron.write_bytes(b"beeld" * 200)
            telling = {"n": 0}

            def flaky(bronpad, doelpunt):
                telling["n"] += 1
                if telling["n"] == 1:
                    raise OSError("verbinding weg")
                Path(doelpunt).write_bytes(Path(bronpad).read_bytes())

            uit = herstel_van_netwerkval(bron, Path(tmp) / "doel.mov", pogingen=3, kopieer=flaky)
            self.assertEqual(uit["status"], "hersteld")
            self.assertEqual(uit["pogingen_gebruikt"], 2)

    def test_mislukt_na_alle_pogingen(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            bron = Path(tmp) / "clip.mov"
            bron.write_bytes(b"beeld" * 200)

            def altijd_fout(bronpad, doelpunt):
                raise OSError("netwerk onbereikbaar")

            uit = herstel_van_netwerkval(bron, Path(tmp) / "doel.mov", pogingen=3,
                                         kopieer=altijd_fout)
            self.assertEqual(uit["status"], "mislukt")
            self.assertEqual(uit["pogingen_gebruikt"], 3)

    def test_ontbrekend_bestand_is_niet_vast_te_stellen(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            uit = herstel_van_netwerkval(Path(tmp) / "geen.mov", Path(tmp) / "doel.mov")
            self.assertEqual(uit["status"], "niet vast te stellen")


class VoorbereidenVoorMontageTest(unittest.TestCase):
    def test_zet_bestanden_in_de_montage_indeling(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            bron = Path(tmp) / "kaart"
            bron.mkdir()
            (bron / "clip.mov").write_bytes(b"beeld" * 100)
            (bron / "geluid.wav").write_bytes(b"audio" * 100)
            uit = voorbereiden_voor_montage(
                [{"pad": str(bron / "clip.mov"), "soort": "beeld"},
                 {"pad": str(bron / "geluid.wav"), "soort": "audio"}],
                doelmap=Path(tmp) / "montage")
            self.assertEqual(uit["status"], "geplaatst")
            self.assertTrue((Path(tmp) / "montage" / "01_BEELD" / "clip.mov").is_file())
            self.assertTrue((Path(tmp) / "montage" / "02_AUDIO" / "geluid.wav").is_file())

    def test_zonder_soort_raadt_de_extensie_proxy(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            bron = Path(tmp) / "kaart"
            bron.mkdir()
            (bron / "clip.mov").write_bytes(b"x")
            uit = voorbereiden_voor_montage([{"pad": str(bron / "clip.mov")}],
                                            doelmap=Path(tmp) / "montage")
            self.assertEqual(uit["bestanden"][0]["map"], "03_PROXY")

    def test_leeg_is_niet_vast_te_stellen(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            uit = voorbereiden_voor_montage([], doelmap=Path(tmp) / "montage")
            self.assertEqual(uit["status"], "niet vast te stellen")


class RapportVanDoorvoerTest(unittest.TestCase):
    def test_telt_per_bestemming_op(self) -> None:
        uit = rapport_van_doorvoer([
            {"doel": "nas", "bytes": 1000, "seconden": 1.0},
            {"doel": "nas", "bytes": 3000, "seconden": 1.0},
            {"doel": "band", "bytes": 2000, "seconden": 2.0},
        ])
        self.assertEqual(uit["status"], "rapport")
        self.assertEqual(uit["totaal_bestanden"], 3)
        self.assertEqual(uit["totaal_bytes"], 6000)
        nas = next(r for r in uit["doelen"] if r["doel"] == "nas")
        self.assertEqual(nas["bytes"], 4000)

    def test_geen_regels_is_niet_vast_te_stellen(self) -> None:
        self.assertEqual(rapport_van_doorvoer([])["status"], "niet vast te stellen")


class BoekhoudingTest(unittest.TestCase):
    def test_alle_twintig_opties_hebben_een_functie(self) -> None:
        self.assertEqual(len(OPTIES), 20)
        self.assertEqual([n for n, _, _ in OPTIES], list(range(821, 841)))
        for _, _, functie in OPTIES:
            self.assertTrue(callable(getattr(d, functie)), functie)

    def test_nog_na_te_gaan_noemt_de_reden(self) -> None:
        self.assertTrue(NOG_NA_TE_GAAN)
        for punt in NOG_NA_TE_GAAN:
            self.assertTrue(punt["onderwerp"])
            self.assertTrue(punt["waarom"])

    def test_beschrijf_bevat_alle_namen(self) -> None:
        tekst = d.beschrijf()
        for _, _, functie in OPTIES:
            self.assertIn(functie, tekst)

    def test_elke_functie_gaten_geeft_status_bewijs_en_reden(self) -> None:
        # Elke functie hoort bij ontbrekende gegevens 'niet vast te stellen' met bewijs
        # te melden, in plaats van een waarde te verzinnen.
        gevallen = {
            "snelle_kaartuitlezing": lambda: snelle_kaartuitlezing(0, []),
            "meerdere_doelen": lambda: meerdere_doelen(0, []),
            "netwerkversnelling": lambda: netwerkversnelling(0, []),
            "voorrang_aan_spoed": lambda: voorrang_aan_spoed([]),
            "wachtrij": lambda: wachtrij([]),
            "doorvoer_met_prioriteit": lambda: doorvoer_met_prioriteit([]),
            "rapport_van_doorvoer": lambda: rapport_van_doorvoer([]),
        }
        for naam, aanroep in gevallen.items():
            uit = aanroep()
            self.assertEqual(uit["status"], "niet vast te stellen", naam)
            self.assertIn("bewijs", uit)
            self.assertIn("reden", uit)


if __name__ == "__main__":  # pragma: no cover
    unittest.main()
