"""Tests voor het robuustheidsblok: filters, leesfouten, hervatten, ruimte, tempo."""
import json
import os
import shutil
import tempfile
import threading
import time
import unittest
from pathlib import Path
from unittest import mock

import werdens_media_ingest as ingest


class FilterTests(unittest.TestCase):
    def _kaart(self, root: Path) -> Path:
        source = root / "card"
        (source / "PRIVATE" / "CLIPS").mkdir(parents=True)
        (source / "PRIVATE" / "CLIPS" / "clip001.MOV").write_bytes(b"video" * 50)
        (source / "PRIVATE" / "CLIPS" / "thumb001.THM").write_bytes(b"thumb")
        (source / ".DS_Store").write_bytes(b"mac")
        (source / "Thumbs.db").write_bytes(b"win")
        (source / "bezig.tmp").write_bytes(b"half")
        (source / ".Spotlight-V100").mkdir()
        (source / ".Spotlight-V100" / "store.db").write_bytes(b"index")
        (source / "PRIVATE" / "._clip001.MOV").write_bytes(b"apple")
        return source

    def test_systeembestanden_en_thumbnails_worden_overgeslagen(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            source = self._kaart(root)
            a, b = root / "a", root / "b"
            a.mkdir(); b.mkdir()
            result = ingest.ingest_card(source, [a, b], "KAART-1", "Draaidag 1")
            self.assertEqual(result["status"], "verified")
            self.assertEqual([item["path"] for item in result["skipped_files"]],
                             [".DS_Store", ".Spotlight-V100/store.db", "PRIVATE/._clip001.MOV",
                              "PRIVATE/CLIPS/thumb001.THM", "Thumbs.db", "bezig.tmp"])
            self.assertEqual(result["file_count"], 1)
            gekopieerd = a / "Draaidag_1" / "KAART-1"
            self.assertTrue(gekopieerd.joinpath("PRIVATE/CLIPS/clip001.MOV").is_file())
            self.assertFalse(gekopieerd.joinpath(".DS_Store").exists())
            self.assertEqual(result["manifest"]["skipped_files"], result["skipped_files"])
            self.assertTrue(any("overgeslagen" in w for w in result["warnings"]))

    def test_alles_meenemen_zet_de_filters_uit(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            source = self._kaart(root)
            a, b = root / "a", root / "b"
            a.mkdir(); b.mkdir()
            result = ingest.ingest_card(source, [a, b], "KAART-2", "Draaidag 2",
                                        skip_system_files=False)
            self.assertEqual(result["skipped_files"], [])
            self.assertEqual(result["file_count"], 7)

    def test_eigen_uitsluitpatroon(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            source = root / "card"
            source.mkdir()
            (source / "clip.MOV").write_bytes(b"beeld")
            (source / "clip.LRV").write_bytes(b"proxy")
            a, b = root / "a", root / "b"
            a.mkdir(); b.mkdir()
            result = ingest.ingest_card(source, [a, b], "KAART-3", "Draaidag 3",
                                        skip_patterns=["*.LRV"])
            self.assertEqual([item["path"] for item in result["skipped_files"]], ["clip.LRV"])
            self.assertEqual(result["skipped_files"][0]["reason"],
                             ingest.SKIP_REASONS["eigen"])
            self.assertEqual(result["file_count"], 1)


class LeesfoutTests(unittest.TestCase):
    def test_een_onleesbaar_bestand_stopt_de_ingest_niet(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            source = root / "card"
            source.mkdir()
            (source / "goed.mov").write_bytes(b"goed" * 100)
            (source / "kapot.mov").write_bytes(b"kapot" * 100)
            a, b = root / "a", root / "b"
            a.mkdir(); b.mkdir()
            echt = ingest._vertraagd_lezen

            def leesfout(src_file, out_file, **opties):
                if Path(src_file).name == "kapot.mov":
                    raise OSError("[Errno 5] Invoer-/uitvoerfout tijdens het lezen")
                return echt(src_file, out_file, **opties)

            with mock.patch.object(ingest, "_vertraagd_lezen", leesfout):
                result = ingest.ingest_card(source, [a, b], "KAART-4", "Draaidag 4")
            self.assertEqual(result["status"], "partial")
            self.assertEqual([item["path"] for item in result["failed_files"]], ["kapot.mov"])
            self.assertEqual(result["file_count"], 1)
            self.assertTrue(result["read_errors"])
            self.assertTrue(any("konden niet gelezen" in w for w in result["warnings"]))
            for dest in (a, b):
                gekopieerd = dest / "Draaidag_4" / "KAART-4"
                self.assertTrue(gekopieerd.joinpath("goed.mov").is_file())
                self.assertFalse(gekopieerd.joinpath("kapot.mov").exists())
                self.assertEqual(ingest.verify_manifest(gekopieerd / "WERDENS_MEDIA_SHA256.json")["status"],
                                 "verified")


class HervatTests(unittest.TestCase):
    def _kaart(self, root: Path, aantal: int = 4) -> Path:
        source = root / "card"
        source.mkdir()
        for nummer in range(aantal):
            (source / f"clip{nummer:03d}.mov").write_bytes(b"beeld" * 200)
        return source

    def test_gestopte_ingest_gaat_verder_waar_hij_gebleven_was(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            source = self._kaart(root)
            a, b = root / "a", root / "b"
            a.mkdir(); b.mkdir()
            stop = threading.Event()

            def melding(stand):
                if stand["files_done"] >= 2:
                    stop.set()

            with self.assertRaises(ingest.IngestCancelled):
                ingest.ingest_card(source, [a, b], "KAART-5", "Draaidag 5",
                                   progress=melding, cancel_event=stop)
            tussenstanden = list((a / "Draaidag_5").glob(".KAART-5.incomplete-*"))
            self.assertEqual(len(tussenstanden), 1)
            journal = json.loads((tussenstanden[0] / ingest.JOURNAL_NAME).read_text(encoding="utf-8"))
            self.assertEqual(len(journal["files"]), 2)

            result = ingest.ingest_card(source, [a, b], "KAART-5", "Draaidag 5")
            self.assertEqual(result["status"], "verified")
            self.assertEqual(result["resumed_files"], 2)
            self.assertEqual(result["copied_files"], 2)
            self.assertEqual(result["file_count"], 4)
            self.assertTrue(any("hergebruikt" in w for w in result["warnings"]))
            self.assertEqual(list(a.glob(".KAART-5.incomplete-*")), [])
            self.assertTrue((a / "Draaidag_5" / "KAART-5" / "WERDENS_MEDIA_SHA256.json").is_file())

    def test_geen_vervolg_start_opnieuw(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            source = self._kaart(root, aantal=3)
            a, b = root / "a", root / "b"
            a.mkdir(); b.mkdir()
            stop = threading.Event()
            with self.assertRaises(ingest.IngestCancelled):
                ingest.ingest_card(source, [a, b], "KAART-6", "Draaidag 6",
                                   progress=lambda s: stop.set() if s["files_done"] >= 1 else None,
                                   cancel_event=stop)
            result = ingest.ingest_card(source, [a, b], "KAART-6", "Draaidag 6", resume=False)
            self.assertEqual(result["status"], "verified")
            self.assertEqual(result["resumed_files"], 0)
            self.assertEqual(result["copied_files"], 3)

    def test_tussenstand_opruimen(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            source = self._kaart(root, aantal=3)
            a, b = root / "a", root / "b"
            a.mkdir(); b.mkdir()
            stop = threading.Event()
            with self.assertRaises(ingest.IngestCancelled):
                ingest.ingest_card(source, [a, b], "KAART-7", "Draaidag 7",
                                   progress=lambda s: stop.set() if s["files_done"] >= 1 else None,
                                   cancel_event=stop)
            uitkomst = ingest.discard_incomplete(a, "KAART-7", "Draaidag 7")
            self.assertEqual(uitkomst["count"], 1)
            self.assertEqual(list(a.glob(".KAART-7.incomplete-*")), [])

    def test_pauzeren_en_daarna_doorgaan(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            source = self._kaart(root, aantal=3)
            a, b = root / "a", root / "b"
            a.mkdir(); b.mkdir()
            pauze = threading.Event()
            pauze.set()

            def hervat():
                time.sleep(0.4)
                pauze.clear()

            threading.Thread(target=hervat, daemon=True).start()
            begin = time.monotonic()
            result = ingest.ingest_card(source, [a, b], "KAART-8", "Draaidag 8", pause_event=pauze)
            self.assertGreaterEqual(time.monotonic() - begin, 0.35)
            self.assertEqual(result["status"], "verified")


class RuimteTests(unittest.TestCase):
    def test_prognose_zonder_kopieren(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            source = root / "card"
            source.mkdir()
            (source / "clip.mov").write_bytes(b"x" * 2048)
            (source / ".DS_Store").write_bytes(b"mac")
            a, b = root / "a", root / "b"
            a.mkdir(); b.mkdir()
            uitkomst = ingest.ruimte_prognose_opdracht(source, [a, b])
            self.assertEqual(uitkomst["status"], "past")
            self.assertEqual(uitkomst["files"], 1)
            self.assertEqual(uitkomst["needed_bytes"], 2048)
            self.assertEqual(len(uitkomst["space_prognosis"]), 2)
            self.assertIsNotNone(uitkomst["space_prognosis"][0]["used_percent"])

    def test_te_weinig_ruimte_wordt_gemeld(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            source = root / "card"
            source.mkdir()
            (source / "clip.mov").write_bytes(b"x" * 4096)
            a, b = root / "a", root / "b"
            a.mkdir(); b.mkdir()
            klein = shutil._ntuple_diskusage(1000, 0, 1000)
            with mock.patch.object(ingest.shutil, "disk_usage", return_value=klein):
                uitkomst = ingest.ruimte_prognose_opdracht(source, [a, b])
                self.assertEqual(uitkomst["status"], "onvoldoende_ruimte")
                self.assertTrue(uitkomst["first_to_fill"])
                with self.assertRaises(OSError):
                    ingest.ingest_card(source, [a, b], "KAART-9", "Draaidag 9")


class TempoTests(unittest.TestCase):
    def test_vertraging_per_bestand(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            source = root / "card"
            source.mkdir()
            for nummer in range(3):
                (source / f"clip{nummer}.mov").write_bytes(b"beeld" * 100)
            a, b = root / "a", root / "b"
            a.mkdir(); b.mkdir()
            begin = time.monotonic()
            result = ingest.ingest_card(source, [a, b], "KAART-10", "Draaidag 10",
                                        file_delay_seconds=0.2)
            self.assertGreaterEqual(time.monotonic() - begin, 0.35)
            self.assertEqual(result["status"], "verified")

    def test_doorvoerplafond_remt_af(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            source = root / "card"
            source.mkdir()
            (source / "groot.mov").write_bytes(os.urandom(4 * 1024 * 1024))
            a, b = root / "a", root / "b"
            a.mkdir(); b.mkdir()
            begin = time.monotonic()
            result = ingest.ingest_card(source, [a, b], "KAART-11", "Draaidag 11",
                                        max_megabytes_per_second=8.0)
            self.assertGreaterEqual(time.monotonic() - begin, 0.4)
            self.assertGreater(result["throughput_mbps"], 0)

    def test_trage_kaart_wordt_gemeld(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            source = root / "card"
            source.mkdir()
            (source / "clip.mov").write_bytes(os.urandom(2 * 1024 * 1024))
            a, b = root / "a", root / "b"
            a.mkdir(); b.mkdir()
            with mock.patch.object(ingest, "SLOW_CARD_MBPS", 10 ** 9):
                result = ingest.ingest_card(source, [a, b], "KAART-12", "Draaidag 12")
            self.assertTrue(result["slow_card"])
            self.assertTrue(any("Trage kaart" in w for w in result["warnings"]))
            self.assertEqual(result["status"], "verified")


if __name__ == "__main__":
    unittest.main()
