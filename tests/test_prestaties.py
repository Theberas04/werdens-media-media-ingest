"""Tests voor bestandsvolgorde, parallelle stromen en buffergrootte.

Deze drie horen bij elkaar: de volgorde bepaalt welk bestand eerst gaat, de
stromen bepalen hoeveel er tegelijk lopen en de buffer bepaalt hoe groot elke
lees- en schrijfactie is. De uitkomst mag nooit veranderen door die keuzes.
"""
from __future__ import annotations

import hashlib
import json
import tempfile
import unittest
from pathlib import Path

import werdens_media_ingest as ingest


def maak_kaart(root: Path, groottes: dict[str, int]) -> Path:
    bron = root / "card"
    bron.mkdir()
    for naam, grootte in groottes.items():
        (bron / naam).write_bytes(bytes([7]) * grootte)
    return bron


def sha256(pad: Path) -> str:
    digest = hashlib.sha256()
    with pad.open("rb") as bestand:
        while blok := bestand.read(1024 * 1024):
            digest.update(blok)
    return digest.hexdigest()


GROOTTES = {"clip_klein.mov": 200_000, "clip_midden.mov": 1_500_000,
            "clip_groot.mov": 3_000_000, "clip_kleinst.mov": 50_000}


class VolgordeTests(unittest.TestCase):
    def test_sorteer_bestanden_klein_eerst(self):
        with tempfile.TemporaryDirectory() as tmp:
            bron = maak_kaart(Path(tmp), GROOTTES)
            paden = sorted(bron.iterdir())
            klein = ingest.sorteer_bestanden(paden, "klein-eerst")
            self.assertEqual([p.name for p in klein][0], "clip_kleinst.mov")
            self.assertEqual([p.name for p in klein][-1], "clip_groot.mov")
            groottes = [p.stat().st_size for p in klein]
            self.assertEqual(groottes, sorted(groottes))

    def test_sorteer_bestanden_groot_eerst(self):
        with tempfile.TemporaryDirectory() as tmp:
            bron = maak_kaart(Path(tmp), GROOTTES)
            paden = sorted(bron.iterdir())
            groot = ingest.sorteer_bestanden(paden, "groot-eerst")
            self.assertEqual([p.name for p in groot][0], "clip_groot.mov")
            groottes = [p.stat().st_size for p in groot]
            self.assertEqual(groottes, sorted(groottes, reverse=True))

    def test_sorteer_bestanden_map_houdt_volgorde(self):
        with tempfile.TemporaryDirectory() as tmp:
            bron = maak_kaart(Path(tmp), GROOTTES)
            paden = sorted(bron.iterdir())
            self.assertEqual(ingest.sorteer_bestanden(paden, "map"), paden)

    def test_onbekende_volgorde_faalt(self):
        with tempfile.TemporaryDirectory() as tmp:
            bron = maak_kaart(Path(tmp), GROOTTES)
            with self.assertRaises(ValueError):
                ingest.sorteer_bestanden(sorted(bron.iterdir()), "van-groot-naar-klein")

    def test_ingest_kopieert_klein_eerst(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            bron = maak_kaart(root, GROOTTES)
            a, b = root / "a", root / "b"
            a.mkdir()
            b.mkdir()
            volgorde: list[str] = []

            def melding(stand):
                if stand["current"] not in volgorde:
                    volgorde.append(stand["current"])

            result = ingest.ingest_card(bron, [a, b], "KAART-1", "Draaidag 1",
                                        order="klein-eerst", progress=melding)
            self.assertEqual(result["status"], "verified")
            self.assertEqual(result["file_order"], "klein-eerst")
            self.assertEqual(volgorde[0], "clip_kleinst.mov")
            self.assertEqual(volgorde[-1], "clip_groot.mov")

    def test_ingest_groot_eerst_is_omgekeerd(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            bron = maak_kaart(root, GROOTTES)
            a, b = root / "a", root / "b"
            a.mkdir()
            b.mkdir()
            volgorde: list[str] = []

            def melding(stand):
                if stand["current"] not in volgorde:
                    volgorde.append(stand["current"])

            result = ingest.ingest_card(bron, [a, b], "KAART-2", "Draaidag 2",
                                        order="groot-eerst", progress=melding)
            self.assertEqual(result["status"], "verified")
            self.assertEqual(volgorde[0], "clip_groot.mov")
            self.assertEqual(volgorde[-1], "clip_kleinst.mov")


class StromenEnBufferTests(unittest.TestCase):
    def _ingest(self, root: Path, **extra) -> tuple[dict, Path, Path]:
        root.mkdir(parents=True, exist_ok=True)
        bron = maak_kaart(root, GROOTTES)
        a, b = root / "a", root / "b"
        a.mkdir()
        b.mkdir()
        result = ingest.ingest_card(bron, [a, b], extra.pop("kaart", "KAART-3"),
                                    "Draaidag 3", **extra)
        return result, a, b

    def test_parallelle_stromen_geven_hetzelfde_resultaat(self):
        with tempfile.TemporaryDirectory() as tmp:
            enkel, a1, b1 = self._ingest(Path(tmp) / "een", kaart="KAART-A")
            parallel, a2, b2 = self._ingest(Path(tmp) / "twee", streams=4, kaart="KAART-A")
            self.assertEqual(enkel["status"], "verified")
            self.assertEqual(parallel["status"], "verified")
            self.assertEqual(parallel["streams"], 4)
            self.assertEqual(parallel["file_count"], enkel["file_count"])
            self.assertEqual(parallel["bytes"], enkel["bytes"])
            for naam in GROOTTES:
                self.assertEqual(sha256(a1 / "Draaidag_3" / "KAART-A" / naam),
                                 sha256(a2 / "Draaidag_3" / "KAART-A" / naam))
            manifest = json.loads((a2 / "Draaidag_3" / "KAART-A"
                                   / "WERDENS_MEDIA_SHA256.json").read_text(encoding="utf-8"))
            self.assertEqual(len(manifest["files"]), len(GROOTTES))

    def test_stromen_worden_begrensd(self):
        with tempfile.TemporaryDirectory() as tmp:
            result, a, _b = self._ingest(Path(tmp), streams=99, kaart="KAART-B")
            self.assertEqual(result["streams"], ingest.MAX_STREAMS)
            self.assertEqual(result["status"], "verified")

    def test_buffer_wordt_begrensd_en_werkt(self):
        with tempfile.TemporaryDirectory() as tmp:
            result, a, _b = self._ingest(Path(tmp), buffer_bytes=1, kaart="KAART-C")
            self.assertEqual(result["buffer_bytes"], ingest.MIN_BUFFER)
            self.assertEqual(result["status"], "verified")
            with tempfile.TemporaryDirectory() as tmp2:
                groot, a2, _b2 = self._ingest(Path(tmp2), buffer_bytes=64 * 1024 * 1024 * 4,
                                              kaart="KAART-D")
                self.assertEqual(groot["buffer_bytes"], ingest.MAX_BUFFER)
                self.assertEqual(groot["status"], "verified")

    def test_stromen_met_een_plafond_blijft_gecontroleerd(self):
        with tempfile.TemporaryDirectory() as tmp:
            result, a, b = self._ingest(Path(tmp), streams=2, max_megabytes_per_second=50.0,
                                        kaart="KAART-E")
            self.assertEqual(result["status"], "verified")
            self.assertEqual(result["file_count"], len(GROOTTES))
            self.assertTrue(all(any(pad.iterdir()) for pad in
                                (a / "Draaidag_3" / "KAART-E", b / "Draaidag_3" / "KAART-E")))

    def test_rust_vervalt_bij_parallelle_stromen_met_melding(self):
        with tempfile.TemporaryDirectory() as tmp:
            result, _a, _b = self._ingest(Path(tmp), streams=3, file_delay_seconds=0.5,
                                          kaart="KAART-F")
            self.assertEqual(result["status"], "verified")
            self.assertTrue(any("rust tussen bestanden vervalt" in w
                                for w in result["warnings"]))

    def test_stoppen_met_parallelle_stromen_laat_tussenstand_staan(self):
        import threading
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            bron = maak_kaart(root, {f"clip{nummer}.mov": 400_000 for nummer in range(6)})
            a, b = root / "a", root / "b"
            a.mkdir()
            b.mkdir()
            stop = threading.Event()

            def melding(stand):
                if stand["files_done"] >= 2:
                    stop.set()

            with self.assertRaises(ingest.IngestCancelled):
                ingest.ingest_card(bron, [a, b], "KAART-G", "Draaidag 3",
                                   streams=2, progress=melding, cancel_event=stop)
            tussenstanden = list((a / "Draaidag_3").glob(".KAART-G.incomplete-*"))
            self.assertEqual(len(tussenstanden), 1)
            result = ingest.ingest_card(bron, [a, b], "KAART-G", "Draaidag 3", streams=2)
            self.assertEqual(result["status"], "verified")
            self.assertEqual(result["file_count"], 6)


class InstellingenEnDashboardTests(unittest.TestCase):
    def test_instellingen_kennen_stromen_buffer_en_volgorde(self):
        from applicatie.app_settings import DEFAULTS, LIMITS, SettingsStore

        for sleutel in ("streams", "buffer_bytes", "file_order"):
            self.assertIn(sleutel, DEFAULTS)
            self.assertIn(sleutel, LIMITS)
        with tempfile.TemporaryDirectory() as tmp:
            store = SettingsStore(Path(tmp) / "settings.json")
            store.update(streams=4, buffer_bytes=8 * 1024 * 1024, file_order="groot-eerst")
            self.assertEqual(store.get("streams"), 4)
            self.assertEqual(store.get("buffer_bytes"), 8 * 1024 * 1024)
            self.assertEqual(store.get("file_order"), "groot-eerst")
            herladen = SettingsStore.load(Path(tmp) / "settings.json")
            self.assertEqual(herladen.get("streams"), 4)
            self.assertEqual(herladen.get("file_order"), "groot-eerst")
            with self.assertRaises(ValueError):
                store.set("streams", 99)
            with self.assertRaises(ValueError):
                store.set("file_order", "achterstevoren")

    def test_dashboard_geeft_de_instellingen_door(self):
        bron = (Path(__file__).resolve().parents[1] / "applicatie/dashboard_ui.py").read_text(encoding="utf-8")
        self.assertIn("streams=stromen", bron)
        self.assertIn("buffer_bytes=buffer_bytes", bron)
        self.assertIn("order=volgorde", bron)
        for sleutel in ('"streams"', '"buffer_mb"', '"file_order"'):
            self.assertIn(sleutel, bron)


    def test_status_tabel_heeft_geen_dubbele_sleutels(self):
        """Een dubbele sleutel in STATUS zou een status stilzwijgend overschrijven."""
        import ast
        import collections

        bron = (Path(__file__).resolve().parents[1] / "tools" / "maak_voortgang.py").read_text(
            encoding="utf-8")
        for knoop in ast.walk(ast.parse(bron)):
            if isinstance(knoop, ast.AnnAssign) and getattr(knoop.target, "id", "") == "STATUS":
                sleutels = [ast.literal_eval(sleutel) for sleutel in knoop.value.keys]
                dubbel = [sleutel for sleutel, aantal in collections.Counter(sleutels).items()
                          if aantal > 1]
                self.assertEqual(dubbel, [], f"Dubbele sleutels in STATUS: {dubbel}")
                return
        self.fail("STATUS niet gevonden in tools/maak_voortgang.py")


if __name__ == "__main__":
    unittest.main()
