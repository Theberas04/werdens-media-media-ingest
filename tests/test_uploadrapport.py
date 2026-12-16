"""Tests voor het uploadbewijs en het verzendrapport."""
from __future__ import annotations

import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from klant.rapportage import (MANIFEST, controleer_doel, lees_wachtrij, uploadbewijs,
                        verzendrapport)

WORTEL = Path(__file__).resolve().parent.parent


def maak_kopie(wortel: Path, kaart: str, klant: str, productie: str) -> Path:
    """Een echte gecontroleerde kopie zoals de ingest hem achterlaat."""
    from werdens_media_ingest import ingest_card

    bron = wortel / f"bron-{kaart}"
    bron.mkdir(parents=True, exist_ok=True)
    (bron / f"{kaart}_C001.mov").write_bytes(b"beeld" * 2000)
    a, b = wortel / f"ssd-a-{kaart}", wortel / f"ssd-b-{kaart}"
    a.mkdir(exist_ok=True); b.mkdir(exist_ok=True)
    uitslag = ingest_card(bron, [a, b], kaart, productie, health_check=False, client=klant)
    return Path(uitslag["destinations"][0])


def maak_wachtrij(pad: Path, taken: list[dict]) -> Path:
    pad.write_text(json.dumps({"version": 1, "jobs": taken}, ensure_ascii=False, indent=2),
                   encoding="utf-8")
    return pad


def taak(*, job_id: str, kaart: str, klant: str, productie: str, status: str,
         doel: str = "", bestanden: int | None = 1, bytes_: int | None = 2_000_000,
         fout: str = "", pogingen: int = 0) -> dict:
    return {
        "id": job_id, "source": "/oude/map", "card_id": kaart, "shoot": productie,
        "klant": klant, "datum": "", "status": status, "attempts": pogingen,
        "last_error": fout, "added_utc": "2026-12-15T08:00:00+00:00",
        "completed_utc": "2026-12-15T09:30:00+00:00" if status == "voltooid" else None,
        "files": bestanden, "bytes": bytes_, "target": doel,
    }


class UploadbewijsTests(unittest.TestCase):
    def test_bevestigt_een_kloppende_cloudkopie(self):
        with tempfile.TemporaryDirectory() as tmp:
            wortel = Path(tmp)
            kopie = maak_kopie(wortel, "CAM-U-001", "Kade BV", "Reclamespot Kade")
            wachtrij = maak_wachtrij(wortel / "queue.json", [
                taak(job_id="a1b2c3", kaart="CAM-U-001", klant="Kade BV", productie="Reclamespot Kade",
                     status="voltooid", doel=str(kopie), bestanden=1),
            ])
            tekst = uploadbewijs(wachtrij)
            self.assertIn("# Uploadbewijs", tekst)
            self.assertIn("CAM-U-001", tekst)
            self.assertIn("Kade BV", tekst)
            self.assertIn("**in orde**", tekst)
            self.assertIn("Alle bestanden komen overeen met het manifest.", tekst)
            self.assertIn("certutil", tekst)
            self.assertNotIn("Let op:", tekst)

    def test_meldt_een_ontbrekende_kopie_zonder_te_verzinnen(self):
        with tempfile.TemporaryDirectory() as tmp:
            wortel = Path(tmp)
            wachtrij = maak_wachtrij(wortel / "queue.json", [
                taak(job_id="x1", kaart="CAM-WEG", klant="Kade BV", productie="Weg",
                     status="voltooid", doel=str(wortel / "bestaat-niet")),
            ])
            tekst = uploadbewijs(wachtrij)
            self.assertIn("**ontbreekt**", tekst)
            self.assertIn("Let op:", tekst)
            self.assertNotIn("in orde**", tekst)

    def test_meldt_een_afwijking_als_het_bestand_is_gewijzigd(self):
        with tempfile.TemporaryDirectory() as tmp:
            wortel = Path(tmp)
            kopie = maak_kopie(wortel, "CAM-U-002", "Kade BV", "Kade")
            (kopie / "CAM-U-002_C001.mov").write_bytes(b"aangepast" * 2000)
            wachtrij = maak_wachtrij(wortel / "queue.json", [
                taak(job_id="x2", kaart="CAM-U-002", klant="Kade BV", productie="Kade",
                     status="voltooid", doel=str(kopie)),
            ])
            tekst = uploadbewijs(wachtrij)
            self.assertIn("**afwijking**", tekst)
            self.assertIn("Let op:", tekst)

    def test_map_zonder_manifest_is_niet_te_controleren(self):
        with tempfile.TemporaryDirectory() as tmp:
            leeg = Path(tmp) / "zonder-manifest"
            leeg.mkdir()
            uitslag = controleer_doel(leeg)
            self.assertEqual(uitslag["status"], "zonder manifest")
            self.assertIn(MANIFEST, uitslag["melding"])

    def test_taken_van_voor_het_vastleggen_geven_geen_verzonnen_pad(self):
        with tempfile.TemporaryDirectory() as tmp:
            wortel = Path(tmp)
            wachtrij = maak_wachtrij(wortel / "queue.json", [
                taak(job_id="oud", kaart="CAM-OUD", klant="Kade BV", productie="Oud",
                     status="voltooid", doel=""),
            ])
            tekst = uploadbewijs(wachtrij)
            self.assertIn("onbekend (deze taak is van vóór het vastleggen van het doelpad", tekst)
            self.assertIn("**onbekend**", tekst)

    def test_pad_uit_het_sjabloon_wordt_herberekend_met_de_onedrive_map(self):
        with tempfile.TemporaryDirectory() as tmp:
            wortel = Path(tmp)
            cloud = wortel / "OneDrive"
            kopie = cloud / "Werdens Media Ingest" / "Kade" / "CAM-U-003"
            echt = maak_kopie(wortel, "CAM-U-003", "Kade BV", "Kade")
            kopie.parent.mkdir(parents=True, exist_ok=True)
            echt.rename(kopie)
            wachtrij = maak_wachtrij(wortel / "queue.json", [
                taak(job_id="x3", kaart="CAM-U-003", klant="Kade BV", productie="Kade",
                     status="voltooid", doel=""),
            ])
            tekst = uploadbewijs(wachtrij, onedrive_map=cloud)
            self.assertIn("opnieuw berekend uit het padsjabloon", tekst)
            self.assertIn("**in orde**", tekst)

    def test_beperken_tot_een_taak(self):
        with tempfile.TemporaryDirectory() as tmp:
            wortel = Path(tmp)
            kopie = maak_kopie(wortel, "CAM-U-004", "Kade BV", "Kade")
            wachtrij = maak_wachtrij(wortel / "queue.json", [
                taak(job_id="eerste", kaart="CAM-U-004", klant="Kade BV", productie="Kade",
                     status="voltooid", doel=str(kopie)),
                taak(job_id="tweede", kaart="CAM-ANDER", klant="Kade BV", productie="Kade",
                     status="voltooid", doel=str(wortel / "weg")),
            ])
            tekst = uploadbewijs(wachtrij, job_id="eerste")
            self.assertIn("CAM-U-004", tekst)
            self.assertNotIn("CAM-ANDER", tekst)

    def test_onbekende_taak_wordt_gemeld(self):
        with tempfile.TemporaryDirectory() as tmp:
            wachtrij = maak_wachtrij(Path(tmp) / "queue.json", [])
            with self.assertRaises(ValueError):
                uploadbewijs(wachtrij, job_id="bestaat-niet")

    def test_zonder_voltooide_upload_geen_verzonnen_bevestiging(self):
        with tempfile.TemporaryDirectory() as tmp:
            wachtrij = maak_wachtrij(Path(tmp) / "queue.json", [
                taak(job_id="wacht", kaart="CAM-W", klant="Kade BV", productie="Kade", status="wachtend"),
            ])
            tekst = uploadbewijs(wachtrij)
            self.assertIn("Nog geen upload afgerond", tekst)

    def test_kapotte_wachtrij_wordt_gemeld(self):
        with tempfile.TemporaryDirectory() as tmp:
            pad = Path(tmp) / "queue.json"
            pad.write_text("{geen json", encoding="utf-8")
            with self.assertRaises(ValueError):
                lees_wachtrij(pad)
            goede = Path(tmp) / "leeg.json"
            goede.write_text('{"version": 1}', encoding="utf-8")
            with self.assertRaises(ValueError):
                lees_wachtrij(goede)


class VerzendrapportTests(unittest.TestCase):
    def test_toont_doel_omvang_en_status_per_upload(self):
        with tempfile.TemporaryDirectory() as tmp:
            wortel = Path(tmp)
            kopie = maak_kopie(wortel, "CAM-V-001", "Kade BV", "Kade")
            wachtrij = maak_wachtrij(wortel / "queue.json", [
                taak(job_id="v1", kaart="CAM-V-001", klant="Kade BV", productie="Kade",
                     status="voltooid", doel=str(kopie), bestanden=1, bytes_=3_000_000),
                taak(job_id="v2", kaart="CAM-V-002", klant="Kade BV", productie="Kade",
                     status="wachtend", bestanden=None, bytes_=None),
                taak(job_id="v3", kaart="CAM-V-003", klant="Kade BV", productie="Kade",
                     status="mislukt", fout="UploadError: geen verbinding", pogingen=3),
            ])
            tekst = verzendrapport(wachtrij)
            self.assertIn("Taken in de wachtrij: **3**", tekst)
            self.assertIn("voltooid: **1**", tekst)
            self.assertIn("wachtend: **1**", tekst)
            self.assertIn("mislukt: **1**", tekst)
            self.assertIn("Verzonden: **2.9 MB**", tekst)
            self.assertIn("in orde", tekst)
            self.assertIn("## Niet gelukt", tekst)
            self.assertIn("geen verbinding", tekst)

    def test_zonder_controle_staat_er_niet_nagekeken(self):
        with tempfile.TemporaryDirectory() as tmp:
            wortel = Path(tmp)
            kopie = maak_kopie(wortel, "CAM-V-004", "Kade BV", "Kade")
            wachtrij = maak_wachtrij(wortel / "queue.json", [
                taak(job_id="v4", kaart="CAM-V-004", klant="Kade BV", productie="Kade",
                     status="voltooid", doel=str(kopie)),
            ])
            tekst = verzendrapport(wachtrij, controleer=False)
            self.assertIn("niet nagekeken", tekst)
            self.assertNotIn("in orde", tekst)

    def test_lege_wachtrij_geeft_een_rapport_zonder_taken(self):
        with tempfile.TemporaryDirectory() as tmp:
            wachtrij = maak_wachtrij(Path(tmp) / "queue.json", [])
            tekst = verzendrapport(wachtrij)
            self.assertIn("Taken in de wachtrij: **0**", tekst)
            self.assertNotIn("Niet gelukt", tekst)


class OpdrachtregelTests(unittest.TestCase):
    def test_uploadbewijs_vanaf_de_opdrachtregel(self):
        with tempfile.TemporaryDirectory() as tmp:
            wortel = Path(tmp)
            kopie = maak_kopie(wortel, "CAM-C-001", "Kade BV", "Kade")
            wachtrij = maak_wachtrij(wortel / "queue.json", [
                taak(job_id="c1", kaart="CAM-C-001", klant="Kade BV", productie="Kade",
                     status="voltooid", doel=str(kopie)),
            ])
            uit = subprocess.run([sys.executable, str(WORTEL / "werdens_media_ingest.py"),
                                  "--uploadbewijs", str(wachtrij),
                                  "--rapport-uit", str(wortel / "bewijs.md")],
                                 capture_output=True, text=True, cwd=WORTEL)
            self.assertEqual(uit.returncode, 0, uit.stderr)
            inhoud = (wortel / "bewijs.md").read_text(encoding="utf-8")
            self.assertIn("**in orde**", inhoud)

    def test_verzendrapport_vanaf_de_opdrachtregel(self):
        with tempfile.TemporaryDirectory() as tmp:
            wortel = Path(tmp)
            wachtrij = maak_wachtrij(wortel / "queue.json", [
                taak(job_id="c2", kaart="CAM-C-002", klant="Kade BV", productie="Kade",
                     status="wachtend", bestanden=None, bytes_=None),
            ])
            uit = subprocess.run([sys.executable, str(WORTEL / "werdens_media_ingest.py"),
                                  "--verzendrapport", str(wachtrij)],
                                 capture_output=True, text=True, cwd=WORTEL)
            self.assertEqual(uit.returncode, 0, uit.stderr)
            self.assertIn("CAM-C-002", uit.stdout)
            self.assertIn("wachtend", uit.stdout)

    def test_onbruikbare_wachtrij_geeft_een_duidelijke_fout(self):
        with tempfile.TemporaryDirectory() as tmp:
            uit = subprocess.run([sys.executable, str(WORTEL / "werdens_media_ingest.py"),
                                  "--uploadbewijs", str(Path(tmp) / "bestaat-niet.json")],
                                 capture_output=True, text=True, cwd=WORTEL)
            self.assertEqual(uit.returncode, 2)
            self.assertIn("Geen wachtrijbestand", uit.stderr)

    def test_een_voltooide_upload_onthoudt_het_doelpad(self):
        from doorgifte.onedrive import UploadQueue
        with tempfile.TemporaryDirectory() as tmp:
            wortel = Path(tmp)
            kopie = maak_kopie(wortel, "CAM-D-001", "Kade BV", "Kade")
            cloud = wortel / "OneDrive"
            cloud.mkdir()
            wachtrij = UploadQueue.load(wortel / "queue.json", onedrive_root=cloud)
            taak_ = wachtrij.add(kopie, card_id="CAM-D-001", shoot="Kade", klant="Kade BV")
            uitslag = wachtrij.run_pending(online=True)
            self.assertEqual(uitslag["uploaded"], 1)
            doel = wachtrij.find(taak_["id"])["target"]
            self.assertTrue(Path(doel).is_dir(), doel)
            self.assertTrue(Path(doel, MANIFEST).is_file())

    def test_bewijs_maakt_onderscheid_tussen_media_en_het_manifest(self):
        from doorgifte.onedrive import UploadQueue
        with tempfile.TemporaryDirectory() as tmp:
            wortel = Path(tmp)
            kopie = maak_kopie(wortel, "CAM-D-002", "Kade BV", "Kade")
            cloud = wortel / "OneDrive"
            cloud.mkdir()
            wachtrij = UploadQueue.load(wortel / "queue.json", onedrive_root=cloud)
            wachtrij.add(kopie, card_id="CAM-D-002", shoot="Kade", klant="Kade BV")
            wachtrij.run_pending(online=True)
            tekst = uploadbewijs(wortel / "queue.json")
            self.assertIn("1 mediabestand(en) en het manifest", tekst)
            rapport = verzendrapport(wortel / "queue.json")
            self.assertIn("| CAM-D-002 |", rapport)
            self.assertIn("| 1 |", rapport)


if __name__ == "__main__":
    unittest.main()
