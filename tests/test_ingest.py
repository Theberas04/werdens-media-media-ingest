import hashlib
import json
import tempfile
import unittest
from pathlib import Path

from werdens_media_ingest import ingest_card, verify_manifest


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


    def test_verifies_manifest_against_a_destination(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            payload = b"recorded camera media"
            (root / "clip.MOV").write_bytes(payload)
            manifest = {
                "algorithm": "SHA-256",
                "files": [{
                    "path": "clip.MOV",
                    "size": len(payload),
                    "sha256": hashlib.sha256(payload).hexdigest(),
                }],
            }
            path = root / "WERDENS_MEDIA_SHA256.json"
            path.write_text(json.dumps(manifest), encoding="utf-8")

            result = verify_manifest(path)

            self.assertEqual(result["status"], "verified")
            self.assertEqual(result["checked_files"], 1)
            self.assertEqual(result["mismatches"], [])

    def test_reports_modified_missing_and_unlisted_files(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            expected = {
                "clip.MOV": b"original",
                "sidecar.xml": b"metadata",
            }
            (root / "clip.MOV").write_bytes(b"changed")
            (root / "extra.txt").write_text("unlisted", encoding="utf-8")
            manifest = {
                "algorithm": "SHA-256",
                "files": [
                    {"path": name, "size": len(data), "sha256": hashlib.sha256(data).hexdigest()}
                    for name, data in expected.items()
                ],
            }
            path = root / "WERDENS_MEDIA_SHA256.json"
            path.write_text(json.dumps(manifest), encoding="utf-8")

            result = verify_manifest(path)

            self.assertEqual(result["status"], "mismatch")
            self.assertEqual(result["mismatches"], ["clip.MOV", "sidecar.xml"])
            self.assertEqual(result["extra_files"], ["extra.txt"])

    def test_rejects_manifest_paths_that_escape_destination(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            path = root / "WERDENS_MEDIA_SHA256.json"
            for unsafe_path in ("../outside.mov", ".", "C:/outside.mov"):
                path.write_text(json.dumps({
                    "algorithm": "SHA-256",
                    "files": [{"path": unsafe_path, "size": 1, "sha256": "0" * 64}],
                }), encoding="utf-8")

                with self.assertRaises(ValueError):
                    verify_manifest(path)


    def test_cli_verify_mode_reports_a_verified_copy(self):
        import json as jsonlib
        import subprocess
        import sys

        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            source, a, b = root / "card", root / "copy-a", root / "copy-b"
            source.mkdir(); a.mkdir(); b.mkdir()
            payload = b"cli verify payload"
            (source / "clip.MOV").write_bytes(payload)
            result = ingest_card(source, [a, b], "CLI-001", "CLI shoot")
            manifest = Path(result["destinations"][0]) / "WERDENS_MEDIA_SHA256.json"

            completed = subprocess.run(
                [sys.executable, str(Path(__file__).resolve().parents[1] / "werdens_media_ingest.py"),
                 "--controleer", str(manifest)],
                capture_output=True, text=True, check=False,
            )

            self.assertEqual(completed.returncode, 0, completed.stderr)
            self.assertEqual(jsonlib.loads(completed.stdout)["status"], "verified")

    def test_cli_requires_ingest_arguments_when_not_verifying(self):
        import subprocess
        import sys

        completed = subprocess.run(
            [sys.executable, str(Path(__file__).resolve().parents[1] / "werdens_media_ingest.py")],
            capture_output=True, text=True, check=False,
        )

        self.assertNotEqual(completed.returncode, 0)
        self.assertIn("--bron", completed.stderr)


if __name__ == "__main__":
    unittest.main()
