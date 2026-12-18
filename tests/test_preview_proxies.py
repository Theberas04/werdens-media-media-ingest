"""Tests voor groep EF (zesde boek 2661-2680): preview en proxy's."""
from __future__ import annotations

import hashlib
import os
import tempfile
import time
import unittest
from pathlib import Path

from inname import preview_proxies
from inname.media_preview import MediaFout


def _map() -> Path:
    """Een tijdelijke, bestaande map om in te werken."""
    return Path(tempfile.mkdtemp())


class ProxyresolutieTest(unittest.TestCase):
    """2661 — proxyresolutie kiezen."""

    def test_kies_een_gebruik_en_schaalt_mee(self) -> None:
        uit = preview_proxies.proxyresolutie_kiezen("montage", breedte=4096, hoogte=2160)
        self.assertEqual(uit["nummer"], 2661)
        self.assertEqual(uit["gebruik"], "montage")
        self.assertEqual(uit["specificatie"]["resolutie"], [1920, 1012])
        self.assertEqual(uit["reden"], "")

    def test_onbekend_gebruik_weigert(self) -> None:
        with self.assertRaises(preview_proxies.PreviewFout):
            preview_proxies.proxyresolutie_kiezen("onzin")


class HalveResolutieTest(unittest.TestCase):
    """2662 — halve resolutie preview."""

    def test_halveert_de_resolutie_met_behoud_van_verhouding(self) -> None:
        uit = preview_proxies.halve_resolutie_preview(3840, 2160)
        self.assertEqual(uit["resolutie"], [1920, 1080])
        self.assertTrue(uit["helft"])

    def test_nul_resolutie_weigert(self) -> None:
        with self.assertRaises(preview_proxies.PreviewFout):
            preview_proxies.halve_resolutie_preview(0, 0)


class ScrubproxyTest(unittest.TestCase):
    """2663 — snelle scrubproxy."""

    def test_gebruikt_de_lichtste_codec(self) -> None:
        uit = preview_proxies.snelle_scrubproxy()
        self.assertEqual(uit["nummer"], 2663)
        self.assertEqual(uit["specificatie"]["codec"], "H.265 / HEVC")


class PreviewZonderOmzettenTest(unittest.TestCase):
    """2664 — preview zonder omzetten."""

    def test_scheidt_direct_van_proxy_en_onbekend(self) -> None:
        uit = preview_proxies.preview_zonder_omzetten([
            {"naam": "A.mov", "codec": "h264"},
            {"naam": "B.mov", "codec": "prores_proxy"},
            {"naam": "C.mov"}])
        self.assertEqual(uit["direct"], ["A.mov"])
        self.assertEqual(uit["via_proxy"], ["B.mov"])
        self.assertEqual(uit["onbekend"], ["C.mov"])
        self.assertIn("C.mov", uit["reden"])


class MeerdereProxyformatenTest(unittest.TestCase):
    """2665 — meerdere proxyformaten."""

    def test_naast_elkaar_voor_elk_gebruik(self) -> None:
        uit = preview_proxies.meerdere_proxyformaten(("montage", "beoordeling", "scrub"))
        self.assertEqual(uit["aantal"], 3)
        self.assertEqual([v["gebruik"] for v in uit["varianten"]],
                         ["montage", "beoordeling", "scrub"])

    def test_onbekend_gebruik_wordt_gemeld(self) -> None:
        uit = preview_proxies.meerdere_proxyformaten(("montage", "onzin"))
        self.assertEqual(uit["onbekend"], ["onzin"])
        self.assertIn("onzin", uit["reden"])


class ProxyNaarCloudTest(unittest.TestCase):
    """2666 — proxy naar de cloud zetten."""

    def test_stelt_de_taaklijst_met_de_echte_grootte_samen(self) -> None:
        map_ = _map()
        proxy = map_ / "A001C001_proxy.mov"
        proxy.write_bytes(b"x" * 120)
        uit = preview_proxies.proxy_naar_cloud([proxy], cloud_doel="s3://bucket/proxies")
        self.assertEqual(uit["aantal"], 1)
        self.assertEqual(uit["totaal_bytes"], 120)
        self.assertTrue(uit["taken"][0]["doel"].endswith("A001C001_proxy.mov"))
        self.assertFalse(uit["uitgevoerd"])

    def test_zonder_doel_weigert(self) -> None:
        with self.assertRaises(preview_proxies.PreviewFout):
            preview_proxies.proxy_naar_cloud([], cloud_doel="  ")


class ReviewlinkTest(unittest.TestCase):
    """2667 — reviewlink genereren."""

    def test_maakt_een_link_met_bewijs_en_vervaltijd(self) -> None:
        uit = preview_proxies.reviewlink_genereren("ruwe cut", basis_url="https://vbn.werdens")
        self.assertTrue(uit["link"].startswith("https://vbn.werdens/review/"))
        self.assertTrue(uit["token"])
        self.assertTrue(uit["vervalt"])

    def test_ongeldige_duur_weigert(self) -> None:
        with self.assertRaises(preview_proxies.PreviewFout):
            preview_proxies.reviewlink_genereren("x", basis_url="https://x", geldig_uren=0)


class WatermerkTest(unittest.TestCase):
    """2668 — watermerk op de preview."""

    def test_neemt_de_tekst_en_dekking_over(self) -> None:
        uit = preview_proxies.watermerk_op_preview("WERDENS MEDIA", dekking=0.4)
        self.assertEqual(uit["specificatie"]["tekst"], "WERDENS MEDIA")
        self.assertEqual(uit["specificatie"]["dekking"], 0.4)
        self.assertFalse(uit["uitgevoerd"])

    def test_leeg_watermerk_weigert(self) -> None:
        with self.assertRaises(MediaFout):
            preview_proxies.watermerk_op_preview("   ")


class PreviewTabletTest(unittest.TestCase):
    """2669 — preview op een tablet."""

    def test_schaalt_naar_tabletformaat_in_h264(self) -> None:
        uit = preview_proxies.preview_op_tablet(3840, 2160)
        self.assertEqual(uit["specificatie"]["codec"], "H.264 / AVC")
        self.assertEqual(uit["specificatie"]["resolutie"], [1280, 720])


class ProxiesPerSceneTest(unittest.TestCase):
    """2670 — proxies per scène."""

    def test_groepeert_op_scene(self) -> None:
        uit = preview_proxies.proxies_per_scene([
            {"naam": "A.mov", "scène": "1A"}, {"naam": "B.mov", "scène": "1A"},
            {"naam": "C.mov", "scène": "2B"}])
        self.assertEqual(uit["aantal_groepen"], 2)
        self.assertEqual(uit["groepen"][0]["aantal"], 2)

    def test_clip_zonder_scene_blijft_apart(self) -> None:
        uit = preview_proxies.proxies_per_scene([{"naam": "A.mov"}])
        self.assertEqual(uit["zonder_scene"], ["A.mov"])


class LichteMontageversieTest(unittest.TestCase):
    """2671 — lichte montageversie."""

    def test_gebruikt_de_montagecodec(self) -> None:
        uit = preview_proxies.lichte_montageversie(breedte=4096, hoogte=2160)
        self.assertEqual(uit["specificatie"]["codec"], "Avid DNxHR LB")
        self.assertEqual(uit["nummer"], 2671)


class ProxycacheTest(unittest.TestCase):
    """2672 — proxycache beheren."""

    def test_wijst_oude_exemplaren_aan_en_ruimt_ze_op(self) -> None:
        cache = _map()
        oud = cache / "oud_proxy.mov"
        nieuw = cache / "nieuw_proxy.mov"
        oud.write_bytes(b"x" * 40)
        nieuw.write_bytes(b"y" * 10)
        verleden = time.time() - 40 * 86400
        os.utime(oud, (verleden, verleden))
        uit = preview_proxies.proxycache_beheren(cache, max_leeftijd_dagen=30, opruimen=True)
        self.assertEqual(uit["aantal_oud"], 1)
        self.assertEqual(uit["vrijgemaakt_bytes"], 40)
        self.assertFalse(oud.exists())
        self.assertTrue(nieuw.exists())

    def test_ontbrekende_map_weigert(self) -> None:
        with self.assertRaises(preview_proxies.PreviewFout):
            preview_proxies.proxycache_beheren(_map() / "weg")


class TijdcodePreviewTest(unittest.TestCase):
    """2673 — tijdcode in de preview."""

    def test_neemt_clipnaam_en_tijdcode_over(self) -> None:
        uit = preview_proxies.tijdcode_in_preview(
            [{"naam": "A.mov", "tijdcode": "10:00:00:00"}, {"naam": "B.mov"}])
        self.assertEqual(uit["nummer"], 2673)
        self.assertIn("10:00:00:00", uit["overlays"][0]["tekst"])
        self.assertEqual(uit["zonder_tijdcode"], ["B.mov"])
        self.assertFalse(uit["uitgevoerd"])


class VoorvertoningSetTest(unittest.TestCase):
    """2674 — voorvertoning op de set."""

    def test_zet_de_clips_klaar_met_de_echte_namen(self) -> None:
        uit = preview_proxies.voorvertoning_op_de_set(
            [{"naam": "A.mov", "grootte": 100}, {"naam": "B.mov"}], speler="QuickTime")
        self.assertEqual(uit["aantal"], 2)
        self.assertEqual(uit["clips"][0]["clip"], "A.mov")
        self.assertFalse(uit["uitgevoerd"])


class DirecteProxyBijInnameTest(unittest.TestCase):
    """2675 — directe proxy bij inname."""

    def test_telt_de_clips_en_meldt_dat_coderen_niet_kan(self) -> None:
        bron = _map()
        (bron / "A001C001.mov").write_bytes(b"video")
        (bron / "notities.txt").write_text("geen media", encoding="utf-8")
        uit = preview_proxies.directe_proxy_bij_inname(bron, encoder_beschikbaar=False)
        self.assertEqual(uit["aantal"], 1)
        self.assertIn("geen omzettingsprogramma", uit["reden"])
        self.assertFalse(uit["uitgevoerd"])

    def test_ontbrekende_bronmap_weigert(self) -> None:
        with self.assertRaises(preview_proxies.PreviewFout):
            preview_proxies.directe_proxy_bij_inname(_map() / "weg")


class ProxykleurTest(unittest.TestCase):
    """2676 — proxykleur behouden."""

    def test_waarschuwt_zonder_kleurbox(self) -> None:
        map_ = _map()
        zonder = map_ / "zonder.mov"
        zonder.write_bytes(b"\x00\x00\x00\x18ftyp" + b"\x00" * 32)
        uit = preview_proxies.proxykleur_behouden([zonder])
        self.assertEqual(uit["regels"][0]["toestand"], "ontbreekt")
        self.assertIn("zonder.mov", uit["reden"])

    def test_met_kleurbox_geen_waarschuwing(self) -> None:
        map_ = _map()
        met = map_ / "met.mov"
        met.write_bytes(b"\x00\x00\x00\x18ftypqt  colrnclx\x00\x00")
        uit = preview_proxies.proxykleur_behouden([met])
        self.assertEqual(uit["regels"][0]["toestand"], "aanwezig")
        self.assertEqual(uit["zonder_kleurmetagegevens"], [])


class BufferingTest(unittest.TestCase):
    """2677 — soepele previewbuffering."""

    def test_rekent_de_bufferduur_uit(self) -> None:
        uit = preview_proxies.soepele_previewbuffering(8.0, netwerk_mbps=4.0, blok_mb=2.0)
        self.assertEqual(uit["buffer_seconden"], 4.0)
        self.assertFalse(uit["houdt_bij"])
        self.assertIn("lager dan de bitrate", uit["reden"])

    def test_nul_doorvoer_weigert(self) -> None:
        with self.assertRaises(preview_proxies.PreviewFout):
            preview_proxies.soepele_previewbuffering(8.0, netwerk_mbps=0)


class OpruimenNaMontageTest(unittest.TestCase):
    """2678 — proxy opruimen na montage."""

    def test_ruimt_montageproxy_op_en_bewaart_review(self) -> None:
        map_ = _map()
        montage = map_ / "mt.mov"
        review = map_ / "rv.mp4"
        montage.write_bytes(b"x" * 30)
        review.write_bytes(b"y" * 20)
        uit = preview_proxies.proxy_opruimen_na_montage(
            [{"naam": "mt.mov", "pad": str(montage), "soort": "montage"},
             {"naam": "rv.mp4", "pad": str(review), "soort": "review"}],
            montage_afgerond=True)
        self.assertFalse(montage.exists())
        self.assertTrue(review.exists())
        self.assertEqual(uit["vrijgemaakt_bytes"], 30)

    def test_niets_weg_als_montage_niet_af_is(self) -> None:
        uit = preview_proxies.proxy_opruimen_na_montage(
            [{"naam": "mt.mov", "soort": "montage"}], montage_afgerond=False)
        self.assertTrue(all(b["actie"] == "bewaren" for b in uit["besluiten"]))
        self.assertIn("nog niet afgerond", uit["reden"])


class ReferentiepreviewTest(unittest.TestCase):
    """2679 — referentiepreview delen."""

    def test_legt_de_sha256_van_elk_bestand_vast(self) -> None:
        map_ = _map()
        (map_ / "ref.mov").write_bytes(b"abc")
        uit = preview_proxies.referentiepreview_delen(map_, klant="Werdens")
        self.assertEqual(uit["aantal"], 1)
        verwacht = hashlib.sha256(b"abc").hexdigest()
        self.assertEqual(uit["manifest"]["bestanden"][0]["sha256"], verwacht)

    def test_ontbrekende_map_weigert(self) -> None:
        with self.assertRaises(preview_proxies.PreviewFout):
            preview_proxies.referentiepreview_delen(_map() / "weg")


class PreviewOpAfstandTest(unittest.TestCase):
    """2680 — preview op afstand bekijken."""

    def test_stelt_een_versleutelde_link_met_vervaltijd_samen(self) -> None:
        uit = preview_proxies.preview_op_afstand(basis_url="https://vbn.werdens", geldig_uren=24)
        self.assertIn("/review/", uit["link"])
        self.assertIn("versleutelde verbinding (HTTPS)", uit["eisen"])

    def test_zonder_basisadres_weigert(self) -> None:
        with self.assertRaises(preview_proxies.PreviewFout):
            preview_proxies.preview_op_afstand(basis_url="  ")


class OverzichtTest(unittest.TestCase):
    def test_beschrijf_toont_alle_functienamen(self) -> None:
        tekst = preview_proxies.beschrijf()
        for _, _, functie in preview_proxies.OPTIES:
            self.assertIn(functie, tekst)
        self.assertEqual(len(preview_proxies.OPTIES), 20)

    def test_nummers_lopen_van_2661_tot_2680(self) -> None:
        nummers = [nummer for nummer, _, _ in preview_proxies.OPTIES]
        self.assertEqual(nummers, list(range(2661, 2681)))

    def test_elke_functie_bestaat_echt(self) -> None:
        for nummer, titel, functie in preview_proxies.OPTIES:
            self.assertTrue(callable(getattr(preview_proxies, functie, None)),
                            f"Optie {nummer} ({titel}) mist functie {functie}")

    def test_nog_na_te_gaan_heeft_onderdeel_en_reden(self) -> None:
        for punt in preview_proxies.NOG_NA_TE_GAAN:
            self.assertTrue(punt.get("onderdeel"))
            self.assertTrue(punt.get("reden"))


if __name__ == "__main__":
    unittest.main()
