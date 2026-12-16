"""Meldingen en kanalen (500-boek 161-180).

De veertien kanalen en de zes gebeurtenissen, plus de eerlijke grens: een kanaal dat een sleutel of
apparatuur vraagt zegt wat er mist in plaats van te doen alsof er iets verstuurd is. De kanalen die
het zonder sleutel doen worden hier echt verstuurd (RSS schrijft een bestand, het logboek schrijft
een regel, geluid stuurt een belteken) en de klok van de inactiviteitswacht is vervangbaar, zodat
deze tests niet hoeven te wachten.
"""
from __future__ import annotations

import json
import os
import tempfile
import unittest
from pathlib import Path

from applicatie import notifications
from applicatie.notifications import Inactiviteitswacht, Melder, gebeurtenis, kanaal, kanaalkeuze


def melder_met(**instellingen) -> Melder:
    return Melder(dict(instellingen))


class TabelTests(unittest.TestCase):
    def test_veertien_kanalen_en_zes_gebeurtenissen(self):
        self.assertEqual(len(notifications.KANALEN), 14)
        self.assertEqual(len(notifications.GEBEURTENISSEN), 6)
        self.assertEqual([k.optie for k in notifications.KANALEN], list(range(161, 175)))
        self.assertEqual([g.optie for g in notifications.GEBEURTENISSEN], list(range(175, 181)))

    def test_elk_kanaal_heeft_een_bron_nodig_en_grens(self):
        for k in notifications.KANALEN:
            with self.subTest(kanaal=k.naam):
                self.assertTrue(k.nodig.strip())
                self.assertTrue(k.advies.strip())
                self.assertTrue(k.grens.strip(), "een kanaal zonder grens is een belofte")
                self.assertTrue(k.bron.strip())
                self.assertIn(k.soort, notifications.KANAALSOORTEN)

    def test_elke_gebeurtenis_verwijst_naar_een_bestaand_standaardkanaal(self):
        for g in notifications.GEBEURTENISSEN:
            with self.subTest(gebeurtenis=g.naam):
                self.assertTrue(g.wanneer.strip())
                self.assertTrue(g.grens.strip())
                self.assertIn(g.standaard, notifications.KANAAL_SLEUTELS)

    def test_een_kanaal_is_te_vinden_op_naam_sleutel_en_nummer(self):
        self.assertEqual(kanaal(161).naam, "Sms via CheapConnect")
        self.assertEqual(kanaal("sms").naam, "Sms via CheapConnect")
        self.assertEqual(kanaal("logboek").naam, "Logboekregel")
        self.assertEqual(kanaal("RSS-feed").naam, "RSS-feed")

    def test_onbekend_kanaal_en_onbekende_gebeurtenis_geven_een_fout(self):
        with self.assertRaises(KeyError):
            kanaal("rooksignaal")
        with self.assertRaises(KeyError):
            gebeurtenis("iets anders")
        with self.assertRaises(KeyError):
            kanaal(999)

    def test_gebeurtenis_met_alias(self):
        self.assertEqual(gebeurtenis("klaar").sleutel, "gereed")
        self.assertEqual(gebeurtenis("vol").sleutel, "volle_schijf")
        self.assertEqual(gebeurtenis(177).sleutel, "fout")

    def test_de_tabellen_zijn_tekst_met_alle_regels(self):
        self.assertEqual(len(notifications.kanaal_tabel()), 16)  # kop + streep + 14
        self.assertEqual(len(notifications.gebeurtenis_tabel()), 8)


class EerlijkheidTests(unittest.TestCase):
    """Een kanaal dat niet kan, moet zeggen wat er mist in plaats van te doen alsof."""

    def test_sms_zonder_sleutel_meldt_wat_er_ontbreekt(self):
        uitkomst = melder_met(notify_method="sms").stuur_kanaal("sms", "kop", "tekst")
        self.assertFalse(uitkomst["verstuurd"])
        self.assertIn("niet ingesteld", uitkomst["fout"])

    def test_signal_en_whatsapp_zeggen_zelf_dat_ze_niet_kunnen(self):
        for naam in ("signal", "whatsapp"):
            with self.subTest(kanaal=naam):
                uitkomst = melder_met().stuur_kanaal(naam, "kop", "tekst")
                self.assertFalse(uitkomst["verstuurd"])
                self.assertIn("niets verstuurd", uitkomst["fout"])

    def test_het_statuslampje_vraagt_apparatuur_die_er_niet_is(self):
        uitkomst = melder_met().stuur_kanaal("lampje", "groen", "")
        self.assertFalse(uitkomst["verstuurd"])
        self.assertIn("relais", uitkomst["fout"])

    def test_een_webhook_zonder_adres_wordt_gemeld(self):
        uitkomst = melder_met(notify_method="webhook").stuur_kanaal("webhook", "kop", "tekst")
        self.assertFalse(uitkomst["verstuurd"])

    def test_telegram_zonder_token_wordt_gemeld(self):
        uitkomst = melder_met().stuur_kanaal("telegram", "kop", "tekst")
        self.assertFalse(uitkomst["verstuurd"])
        self.assertIn("token", uitkomst["fout"])


class EchteKanaalTests(unittest.TestCase):
    def test_de_rss_feed_wordt_echt_geschreven_en_groeit(self):
        with tempfile.TemporaryDirectory() as map_:
            pad = Path(map_) / "meldingen.xml"
            melder = melder_met(notify_rss_pad=str(pad))
            eerste = melder.stuur_kanaal("rss", "Eerste", "Kaart 1 klaar")
            tweede = melder.stuur_kanaal("rss", "Tweede", "Kaart 2 klaar")
            self.assertTrue(eerste["verstuurd"])
            self.assertTrue(tweede["verstuurd"])
            inhoud = pad.read_text(encoding="utf-8")
            self.assertEqual(inhoud.count("<item>"), 2)
            self.assertLess(inhoud.index("Tweede"), inhoud.index("Eerste"),
                            "het nieuwste bericht hoort bovenaan")
            self.assertTrue(inhoud.startswith("<rss"), "de titel hoort vóór de items te staan")
            self.assertLess(inhoud.index("<title>Werdens Media innames</title>"), inhoud.index("<item>"))

    def test_de_rss_feed_zonder_pad_wordt_gemeld(self):
        uitkomst = melder_met().stuur_kanaal("rss", "kop", "tekst")
        self.assertFalse(uitkomst["verstuurd"])
        self.assertIn("notify_rss_pad", uitkomst["fout"])

    def test_een_logboekregel_gaat_naar_het_verzegelde_logboek(self):
        regels: list[str] = []
        uitkomst = melder_met().stuur_kanaal("logboek", "Mislukte controle", "kaart 1",
                                             schrijver=regels.append)
        self.assertTrue(uitkomst["verstuurd"])
        self.assertEqual(regels, ["Mislukte controle — kaart 1"])

    def test_een_logboekregel_zonder_logboek_wordt_gemeld(self):
        uitkomst = melder_met().stuur_kanaal("logboek", "kop", "tekst")
        self.assertFalse(uitkomst["verstuurd"])
        self.assertIn("Geen logboek", uitkomst["fout"])

    def test_het_geluidssignaal_geeft_altijd_een_uitkomst(self):
        uitkomst = melder_met().stuur_kanaal("geluid", "kop", "")
        self.assertIn("verstuurd", uitkomst)
        self.assertEqual(uitkomst["kanaal"], "geluid")


class RouteringTests(unittest.TestCase):
    def test_een_kanaal_per_gebeurtenis_gaat_voor(self):
        melder = melder_met(notify_method="uit",
                            notify_kanalen={"gereed": "geluid", "fout": "logboek"})
        self.assertEqual(melder.kanaal_voor("gereed"), "geluid")
        self.assertEqual(melder.kanaal_voor("fout"), "logboek")
        self.assertEqual(melder.kanaal_voor("volle_schijf"), "sms",
                         "zonder keuze geldt de standaard van de gebeurtenis")

    def test_het_algemene_kanaal_geldt_als_er_niets_per_gebeurtenis_is_gekozen(self):
        self.assertEqual(melder_met(notify_method="telegram").kanaal_voor("fout"), "telegram")

    def test_de_kanaalkeuze_mag_ook_json_tekst_zijn(self):
        melder = melder_met(notify_method="uit", notify_kanalen='{"gereed": "push"}')
        self.assertEqual(melder.kanaal_voor("gereed"), "push")

    def test_rommel_in_de_kanaalkeuze_laat_de_melding_niet_omvallen(self):
        self.assertEqual(kanaalkeuze({"notify_kanalen": "{geen json"}), {})
        self.assertEqual(kanaalkeuze({"notify_kanalen": "[1, 2]"}), {})
        self.assertEqual(kanaalkeuze({}), {})

    def test_melden_staat_uit_als_er_niets_gekozen_is(self):
        uitkomst = melder_met().meld("fout", bericht="iets")
        self.assertFalse(uitkomst["verstuurd"])
        self.assertEqual(uitkomst["kanaal"], "uit")

    def test_heeft_kanaal_ziet_een_keuze_per_gebeurtenis(self):
        self.assertFalse(melder_met(notify_method="uit").heeft_kanaal())
        self.assertTrue(melder_met(notify_method="uit", notify_kanalen={"fout": "sms"}).heeft_kanaal())

    def test_melden_loopt_via_het_gekozen_kanaal(self):
        with tempfile.TemporaryDirectory() as map_:
            pad = Path(map_) / "f.xml"
            melder = melder_met(notify_method="uit", notify_kanalen={"fout": "rss"},
                                notify_rss_pad=str(pad))
            uitkomst = melder.meld("fout", onderwerp="Mislukt", bericht="kaart 1")
            self.assertTrue(uitkomst["verstuurd"])
            self.assertEqual(uitkomst["gebeurtenis"], "fout")
            self.assertIn("Mislukt", pad.read_text(encoding="utf-8"))


class GebeurtenisBerichtTests(unittest.TestCase):
    def test_een_klaar_bericht_noemt_de_bestanden_en_de_omvang(self):
        opgevangen: list[tuple[str, str]] = []

        class NepMelder(Melder):
            def meld(self, naam, *, onderwerp="", bericht="", schrijver=None):
                opgevangen.append((naam, bericht))
                return {"verstuurd": True}

        NepMelder({"notify_method": "uit"}).meld_gereed(kaart="CAM-A-001", productie="Bruiloft",
                                               bestanden=421, omvang_bytes=3 * 10 ** 9,
                                               waar="SSD-A/Bruiloft")
        self.assertEqual(opgevangen[0][0], "gereed")
        self.assertIn("421 bestand(en)", opgevangen[0][1])
        self.assertIn("3.0 GB", opgevangen[0][1])
        self.assertIn("SSD-A/Bruiloft", opgevangen[0][1])

    def test_een_volle_schijf_meldt_alleen_onder_de_drempel(self):
        opgevangen: list[tuple[str, str]] = []

        class NepMelder(Melder):
            def meld(self, naam, *, onderwerp="", bericht="", schrijver=None):
                opgevangen.append((naam, bericht))
                return {"verstuurd": True, "kanaal": "sms"}

        melder = NepMelder({"notify_method": "sms"})
        ruim = melder.meld_volle_schijf(pad="D:\\", vrij_bytes=90, totaal_bytes=100, drempel=10)
        self.assertFalse(ruim["verstuurd"])
        self.assertEqual(opgevangen, [], "boven de drempel hoort er niets gemeld te worden")
        vol = melder.meld_volle_schijf(pad="D:\\", vrij_bytes=3, totaal_bytes=100, drempel=10)
        self.assertTrue(vol["verstuurd"])
        self.assertEqual(opgevangen[0][0], "volle_schijf")
        self.assertIn("D:\\", opgevangen[0][1])


class InactiviteitswachtTests(unittest.TestCase):
    def test_geen_bericht_voor_de_drempel_en_precies_een_erna(self):
        gemeld: list[dict] = []
        klok = {"nu": 0.0}

        class NepMelder:
            def meld_inactiviteit(self, *, kaart, seconden, laatste_bestand=""):
                uitkomst = {"verstuurd": True, "kanaal": "webhook", "seconden": seconden,
                            "kaart": kaart}
                gemeld.append(uitkomst)
                return uitkomst

        wacht = Inactiviteitswacht(NepMelder(), kaart="CAM-A-001", drempel_seconden=600,
                                   klok=lambda: klok["nu"])
        klok["nu"] = 300.0
        self.assertIsNone(wacht.controleer(), "na vijf minuten nog niets melden")
        klok["nu"] = 700.0
        eerste = wacht.controleer()
        self.assertIsNotNone(eerste)
        self.assertEqual(len(gemeld), 1)
        klok["nu"] = 900.0
        self.assertIsNone(wacht.controleer(), "niet elke ronde opnieuw melden")
        self.assertEqual(len(gemeld), 1)

    def test_een_voortgangsmelding_zet_de_stilte_terug(self):
        klok = {"nu": 0.0}
        wacht = Inactiviteitswacht(None, drempel_seconden=600, klok=lambda: klok["nu"])
        klok["nu"] = 500.0
        self.assertEqual(wacht.stilte(), 500.0)
        wacht.tik({"card_id": "CAM-B-002"})
        self.assertEqual(wacht.stilte(), 0.0)
        self.assertEqual(wacht.kaart, "CAM-B-002")

    def test_een_drempel_van_nul_zet_de_wacht_uit(self):
        wacht = Inactiviteitswacht(None, drempel_seconden=0, klok=lambda: 10_000.0)
        self.assertIsNone(wacht.controleer())


if __name__ == "__main__":
    unittest.main()
