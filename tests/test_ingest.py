import tempfile
import unittest
from pathlib import Path

from werdens_media_ingest import ingest_card


class IngestTests(unittest.TestCase):
    def test_copies_and_verifies_entire_card_tree_to_two_destinations(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            source = root / "card"
            source.joinpath("PRIVATE", "CLIPS").mkdir(parents=True)
            source.joinpath("PRIVATE", "CLIPS", "clip.MOV").write_bytes(b"video-bytes" * 100)
            source.joinpath("hidden.sidecar").write_bytes(b"metadata")
            a, b = root / "copy-a", root / "copy-b"
            a.mkdir(); b.mkdir()
            result = ingest_card(source, [a, b], "TEST-001", "Demo shoot")
            self.assertEqual(result["status"], "verified")
            self.assertEqual(result["manifest"]["organization"], "Werdens Media")
            self.assertEqual(result["manifest"]["product"], "Werdens Media Media Ingest")
            for dest in (a, b):
                copied = dest / "Demo_shoot" / "TEST-001"
                self.assertEqual(copied.joinpath("PRIVATE/CLIPS/clip.MOV").read_bytes(), b"video-bytes" * 100)
                self.assertEqual(copied.joinpath("hidden.sidecar").read_bytes(), b"metadata")
                self.assertTrue(copied.joinpath("WERDENS_MEDIA_SHA256.json").is_file())

    def test_refuses_source_or_overlapping_destination(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            source = root / "card"
            source.mkdir()
            (source / "clip.mov").write_bytes(b"x")
            a, b = root / "copy-a", root / "copy-b"
            a.mkdir(); b.mkdir()
            with self.assertRaises(ValueError):
                ingest_card(source, [source, b], "CARD", "Shoot")
            with self.assertRaises(ValueError):
                ingest_card(source, [root, b], "CARD", "Shoot")

    def test_never_overwrites_an_existing_job(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            source = root / "card"
            source.mkdir()
            (source / "a.mov").write_bytes(b"source")
            a, b = root / "copy-a", root / "copy-b"
            a.mkdir(); b.mkdir()
            existing = a / "Shoot" / "CARD"
            existing.mkdir(parents=True)
            (existing / "a.mov").write_bytes(b"keep")
            with self.assertRaises(FileExistsError):
                ingest_card(source, [a, b], "CARD", "Shoot")
            self.assertEqual((existing / "a.mov").read_bytes(), b"keep")


if __name__ == "__main__":
    unittest.main()
