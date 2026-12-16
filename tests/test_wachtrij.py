"""Tests voor de uploadwachtrij: sorteren op leeftijd en de mapindeling in de cloud."""
from __future__ import annotations

import json
import tempfile
import unittest
from pathlib import Path

from doorgifte.onedrive import UploadError, UploadQueue

MANIFEST = "WERDENS_MEDIA_SHA256.json"


def maak_kopie(root: Path, naam: str, *, kaart: str, productie: str) -> Path:
    """Een gecontroleerde kopie zoals de ingest hem achterlaat."""
    map_ = root / naam
    map_.mkdir(parents=True, exist_ok=True)
    inhoud = b"clip-bytes" * 100
    (map_ / "clip01.mov").write_bytes(inhoud)
    (map_ / MANIFEST).write_text(json.dumps({
        "organization": "Werdens Media", "product": "Werdens Media Media Ingest",
        "card_id": kaart, "shoot": productie, "algorithm": "SHA-256",
        "created_utc": "2026-12-15T09:00:00+00:00",
        "files": [{"path": "clip01.mov", "size": len(inhoud),
                   "sha256": "0" * 64}],
    }), encoding="utf-8")
    # Het manifest hierboven klopt niet met de inhoud; zet er een echte hash in.
    import hashlib
    digest = hashlib.sha256(inhoud).hexdigest()
    data = json.loads((map_ / MANIFEST).read_text(encoding="utf-8"))
    data["files"][0]["sha256"] = digest
    (map_ / MANIFEST).write_text(json.dumps(data), encoding="utf-8")
    return map_


class WachtrijSorteringTests(unittest.TestCase):
    def _wachtrij(self, tmp: str) -> UploadQueue:
        root = Path(tmp)
        queue = UploadQueue.load(root / "queue.json", onedrive_root=root / "cloud")
        for nummer, (kaart, productie) in enumerate((("CAM-C-003", "Sportdag"), ("CAM-A-001", "Bruiloft"),
                                                     ("CAM-B-002", "Bedrijfsfilm"))):
            kopie = maak_kopie(root, f"kopie{nummer}", kaart=kaart, productie=productie)
            queue.add(kopie, card_id=kaart, shoot=productie)
        # Zet de tijden uit elkaar zodat sorteren op leeftijd iets betekent.
        for job, moment in zip(queue.jobs(), ("2026-12-15T10:00:00+00:00", "2026-12-13T10:00:00+00:00",
                                              "2026-12-14T10:00:00+00:00")):
            job["added_utc"] = moment
        queue.save()
        return queue

    def test_oudste_eerst_is_de_standaard(self):
        with tempfile.TemporaryDirectory() as tmp:
            wachtrij = self._wachtrij(tmp)
            kaarten = [job["card_id"] for job in wachtrij.pending()]
            self.assertEqual(kaarten, ["CAM-A-001", "CAM-B-002", "CAM-C-003"])

    def test_nieuwste_eerst(self):
        with tempfile.TemporaryDirectory() as tmp:
            kaarten = [job["card_id"] for job in self._wachtrij(tmp).pending("nieuwste")]
            self.assertEqual(kaarten, ["CAM-C-003", "CAM-B-002", "CAM-A-001"])

    def test_op_kaartnummer(self):
        with tempfile.TemporaryDirectory() as tmp:
            kaarten = [job["card_id"] for job in self._wachtrij(tmp).pending("kaart")]
            self.assertEqual(kaarten, ["CAM-A-001", "CAM-B-002", "CAM-C-003"])

    def test_onbekende_sortering_valt_terug_op_leeftijd(self):
        with tempfile.TemporaryDirectory() as tmp:
            wachtrij = self._wachtrij(tmp)
            self.assertEqual([job["id"] for job in wachtrij.pending("onzin")],
                             [job["id"] for job in wachtrij.pending("leeftijd")])


class PadindelingTests(unittest.TestCase):
    def _een_taak(self, tmp: str, **kwargs) -> UploadQueue:
        root = Path(tmp)
        queue = UploadQueue.load(root / "queue.json", onedrive_root=root / "cloud", **kwargs)
        kopie = maak_kopie(root, "kopie", kaart="CAM-A-001", productie="Bruiloft Van Dijk")
        queue.add(kopie, card_id="CAM-A-001", shoot="Bruiloft Van Dijk",
                  klant="Familie Van Dijk", datum="2026-12-15")
        return queue

    def test_standaard_blijft_productie_en_kaart(self):
        with tempfile.TemporaryDirectory() as tmp:
            wachtrij = self._een_taak(tmp)
            doel = wachtrij.remote_target(wachtrij.jobs()[0])
            self.assertEqual(doel.parts[-2:], ("Bruiloft Van Dijk", "CAM-A-001"))

    def test_map_per_klant_productie_en_datum(self):
        with tempfile.TemporaryDirectory() as tmp:
            wachtrij = self._een_taak(tmp, remote_template="{klant}/{jaar}/{productie}/{datum}/{kaart}")
            doel = wachtrij.remote_target(wachtrij.jobs()[0])
            self.assertEqual(doel.parts[-5:], ("Familie Van Dijk", "2026", "Bruiloft Van Dijk",
                                               "2026-12-15", "CAM-A-001"))
            self.assertEqual(doel.parts[-6], "Werdens Media Ingest")

    def test_ontbrekende_klant_en_datum_krijgen_een_nette_naam(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            wachtrij = UploadQueue.load(root / "queue.json", onedrive_root=root / "cloud",
                                        remote_template="{klant}/{datum}/{kaart}")
            kopie = maak_kopie(root, "kopie", kaart="CAM-A-001", productie="Bruiloft")
            wachtrij.add(kopie, card_id="CAM-A-001", shoot="Bruiloft")
            wachtrij.jobs()[0]["added_utc"] = "2026-12-15T10:00:00+00:00"
            doel = wachtrij.remote_target(wachtrij.jobs()[0])
            self.assertEqual(doel.parts[-3:], ("Zonder klant", "2026-12-15", "CAM-A-001"))

    def test_rare_tekens_worden_vervangen(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            wachtrij = UploadQueue.load(root / "queue.json", onedrive_root=root / "cloud")
            kopie = maak_kopie(root, "kopie", kaart="CAM-A-001", productie="Bruiloft Van Dijk")
            wachtrij.add(kopie, card_id="CAM-A-001", shoot="Bruiloft: deel 2/3?")
            doel = wachtrij.remote_target(wachtrij.jobs()[0])
            self.assertNotIn("/", doel.parts[-2])
            self.assertNotIn(":", doel.parts[-2])

    def test_onbekende_plaatshouder_wordt_gemeld(self):
        with tempfile.TemporaryDirectory() as tmp:
            wachtrij = self._een_taak(tmp, remote_template="{onzin}/{kaart}")
            with self.assertRaises(UploadError):
                wachtrij.remote_target(wachtrij.jobs()[0])

    def test_zonder_onedrive_map_geen_doelpad(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            wachtrij = UploadQueue.load(root / "queue.json")
            kopie = maak_kopie(root, "kopie", kaart="CAM-A-001", productie="Bruiloft")
            wachtrij.add(kopie, card_id="CAM-A-001", shoot="Bruiloft")
            with self.assertRaises(UploadError):
                wachtrij.remote_target(wachtrij.jobs()[0])


if __name__ == "__main__":
    unittest.main()
