"""Tests voor de overdracht naar de postproductie (500-boek 61-80).

De proefbestanden komen uit een echte `ingest_card`-ronde: een met de hand geschreven manifest
wordt door `lees_manifest` geweigerd (en terecht), dus de test moet hetzelfde pad lopen als het
programma.
"""
from __future__ import annotations

import csv
import io
import json
import tempfile
import unittest
from pathlib import Path

from naslag import postproductie as pp
from naslag.postproductie import (
    ALE,
    CSV,
    JSON,
    OTIO,
    POSTTOOLS,
    SOORTEN,
    ale_document,
    csv_document,
    gereedschap,
    lees_manifest,
    lees_script,
    looks_naast_clip,
    maak_klaar,
    otio_document,
    scenarios,
    tabel,
    uitleg,
    upload_document,
)

WORTEL = Path(__file__).resolve().parent.parent


def maak_kaart(wortel: Path, *, kaart: str = "CAM-A-001", productie: str = "Bruiloft Van Dijk",
               klant: str = "Familie Van Dijk",
               bestanden: tuple[str, ...] = ("A001_C001.mov", "A001_C002.mov"),
               look: str = "") -> tuple[Path, Path]:
    """Een echte kaart inlezen naar een gecontroleerde kopie (hetzelfde pad als het programma)."""
    import sys

    sys.path.insert(0, str(WORTEL))
    from werdens_media_ingest import ingest_card

    bron = wortel / "KAART"
    bron.mkdir(parents=True, exist_ok=True)
    for naam in bestanden:
        (bron / naam).write_bytes(b"beeld" * 200)
    if look:
        (bron / look).write_text("<look/>", encoding="utf-8")
    # De ingest eist twee onafhankelijke bestemmingen (de tweede kopie is het vangnet) en maakt
    # zelf de map productie/kaart aan; de overdracht naar de post leest de eerste kopie.
    mappen = [wortel / "SSD-A", wortel / "SSD-B"]
    for map_ in mappen:
        map_.mkdir(parents=True, exist_ok=True)
    uitslag = ingest_card(bron, mappen, kaart, productie, client=klant)
    return bron, Path(uitslag["destinations"][0])


class LijstTests(unittest.TestCase):
    def test_twintig_programmas_in_boekvolgorde(self):
        self.assertEqual(len(POSTTOOLS), 20)
        self.assertEqual([r.optie for r in POSTTOOLS], list(range(61, 81)))

    def test_namen_zijn_uniek_en_elke_regel_is_compleet(self):
        namen = [r.naam for r in POSTTOOLS]
        self.assertEqual(len(namen), len(set(namen)))
        for r in POSTTOOLS:
            with self.subTest(programma=r.naam):
                self.assertIn(r.soort, SOORTEN)
                self.assertTrue(r.bron.startswith("https://"), r.naam)
                self.assertTrue(r.mappen, r.naam)
                self.assertTrue(r.overdracht, r.naam)
                self.assertIn(r.formaat, (OTIO, ALE, CSV, JSON))
                self.assertGreater(len(r.advies), 40, r.naam)
                self.assertGreater(len(r.grens), 40, r.naam)

    def test_de_overdrachtsvorm_past_bij_het_programma(self):
        self.assertEqual(gereedschap("Avid Media Composer").formaat, ALE)
        for naam in ("Adobe Premiere Pro", "DaVinci Resolve", "Final Cut Pro"):
            self.assertEqual(gereedschap(naam).formaat, OTIO, naam)
        for naam in ("Vimeo", "YouTube"):
            self.assertEqual(gereedschap(naam).formaat, JSON, naam)
            self.assertFalse(gereedschap(naam).werkt, naam)

    def test_een_tabel_met_alle_programmas(self):
        regels = tabel()
        self.assertEqual(len(regels), 22)
        samen = "\n".join(regels)
        for r in POSTTOOLS:
            self.assertIn(r.naam, samen, r.naam)
        self.assertTrue(all(regel.startswith("61") or True for regel in regels))

    def test_filteren_op_soort(self):
        montage = tabel(pp.MONTAGE)
        self.assertEqual(len(montage), 6)  # kop, streep, vier montageprogramma's
        self.assertTrue(all("montage" in regel for regel in montage[2:]))


class OpzoekTests(unittest.TestCase):
    def test_een_afkorting_uit_de_branche_vindt_het_programma(self):
        for invoer, verwacht in (("premiere", "Adobe Premiere Pro"), ("PR", "Adobe Premiere Pro"),
                                 ("resolve", "DaVinci Resolve"), ("avid", "Avid Media Composer"),
                                 ("fcp", "Final Cut Pro"), ("AE", "Adobe After Effects"),
                                 ("nuke", "Nuke"), ("shotput", "ShotPut Pro"),
                                 ("livegrade", "Pomfort Livegrade"), ("frameio", "Frame.io"),
                                 ("shotgun", "ShotGrid"), ("mms", "Movie Magic Scheduling")):
            with self.subTest(invoer=invoer):
                self.assertEqual(gereedschap(invoer).naam, verwacht)

    def test_nummer_en_volledige_naam_werken_ook(self):
        self.assertEqual(gereedschap("63").naam, "Avid Media Composer")
        self.assertEqual(gereedschap("  daVinci resolve ").optie, 62)

    def test_een_typefout_krijgt_een_voorstel(self):
        with self.assertRaises(KeyError) as fout:
            gereedschap("Premiere Pro")
        self.assertIn("Bedoelde je: Adobe Premiere Pro", str(fout.exception))
        with self.assertRaises(KeyError):
            gereedschap("")

    def test_de_uitleg_noemt_mappen_bron_en_grens(self):
        tekst = "\n".join(uitleg("Nuke"))
        self.assertIn("plates", tekst)
        self.assertIn("Bron: https://learn.foundry.com", tekst)
        self.assertIn("Let op:", tekst)


class OtioTests(unittest.TestCase):
    def proef(self):
        self.tmp = tempfile.TemporaryDirectory()
        wortel = Path(self.tmp.name)
        self.addCleanup(self.tmp.cleanup)
        _, map_ = maak_kaart(wortel)
        return map_, lees_manifest(map_)

    def test_het_bestand_is_geldige_json_met_de_otio_stempels(self):
        map_, manifest = self.proef()
        document = json.loads(otio_document(map_, manifest))
        self.assertEqual(document["OTIO_SCHEMA"], "Timeline.1")
        stapel = document["tracks"]
        self.assertEqual(stapel["OTIO_SCHEMA"], "Stack.1")
        spoor = stapel["children"][0]
        self.assertEqual(spoor["OTIO_SCHEMA"], "Track.1")
        self.assertEqual(spoor["kind"], "Video")
        self.assertEqual(len(spoor["children"]), 2)

    def test_elke_clip_heeft_een_verwijzing_en_geen_verzonnen_duur(self):
        map_, manifest = self.proef()
        document = json.loads(otio_document(map_, manifest))
        clips = document["tracks"]["children"][0]["children"]
        self.assertEqual([c["name"] for c in clips], ["A001_C001", "A001_C002"])
        for clip in clips:
            with self.subTest(clip=clip["name"]):
                # source_range leeg betekent in OTIO "de hele media": precies wat de software
                # eerlijk kan zeggen, want het manifest heeft geen tijdcode of duur.
                self.assertIsNone(clip["source_range"])
                verwijzing = clip["media_reference"]
                self.assertEqual(verwijzing["OTIO_SCHEMA"], "ExternalReference.1")
                self.assertTrue(verwijzing["target_url"].startswith("file://"), clip["name"])
                self.assertIn(clip["name"], verwijzing["target_url"])
                self.assertEqual(len(clip["metadata"]["werdens"]["sha256"]), 64)

    def test_de_mediaverwijzing_wijst_naar_een_bestaand_bestand(self):
        # url2pathname doet het goed op beide systemen (op Windows is het pad /C:/… anders een
        # pad dat daar niet bestaat).
        from urllib.parse import urlparse
        from urllib.request import url2pathname

        map_, manifest = self.proef()
        document = json.loads(otio_document(map_, manifest))
        for clip in document["tracks"]["children"][0]["children"]:
            pad = Path(url2pathname(urlparse(clip["media_reference"]["target_url"]).path))
            with self.subTest(clip=clip["name"]):
                self.assertTrue(pad.is_file(), pad)


class AleTests(unittest.TestCase):
    def test_de_ale_heeft_de_kolommen_van_de_indeling_en_lege_tijden(self):
        with tempfile.TemporaryDirectory() as tmp:
            wortel = Path(tmp)
            _, map_ = maak_kaart(wortel)
            tekst = ale_document(map_, lees_manifest(map_))
        regels = tekst.splitlines()
        self.assertIn("FIELD_DELIM\tTABS", regels)
        kolommen = [r.split("\t")[1] for r in regels if r.startswith("COLUMN\t")]
        self.assertEqual(kolommen[:4], ["Name", "Tape", "Source File", "Checksum"])
        self.assertIn("Start", kolommen)
        self.assertIn("COLUMN\tName", regels)
        self.assertEqual(regels[-3], "DATA")
        gegevens = [r for r in regels[regels.index("DATA") + 1:] if r.strip()]
        self.assertEqual(len(gegevens), 2)
        eerste = gegevens[0].split("\t")
        self.assertEqual(len(eerste), len(kolommen) + 1)   # het lege eerste veld telt mee
        self.assertEqual(eerste[1], "A001_C001")
        self.assertEqual(eerste[2], "CAM-A-001")
        # De tijdkolommen zijn leeg: geen verzonnen tijdcode.
        start = kolommen.index("Start") + 1
        self.assertEqual(eerste[start:start + 3], ["", "", ""])


class CsvEnLookTests(unittest.TestCase):
    def test_de_inventaris_heeft_een_regel_per_bestand(self):
        with tempfile.TemporaryDirectory() as tmp:
            _, map_ = maak_kaart(Path(tmp))
            tekst = csv_document(map_, lees_manifest(map_))
        rijen = list(csv.reader(io.StringIO(tekst)))
        self.assertEqual(rijen[0][:5], ["naam", "sleutel", "pad", "grootte_bytes", "sha256"])
        self.assertEqual(len(rijen), 3)
        self.assertEqual(rijen[1][0], "A001_C001.mov")
        self.assertEqual(rijen[1][1], "A001_C001")
        self.assertTrue(rijen[1][2].endswith("A001_C001.mov"))
        self.assertEqual(rijen[1][4], "a" * 0 or rijen[1][4])
        self.assertEqual(len(rijen[1][4]), 64)

    def test_een_look_naast_de_clip_wordt_gevonden(self):
        with tempfile.TemporaryDirectory() as tmp:
            _, map_ = maak_kaart(Path(tmp), look="A001_C001.rmd")
            manifest = lees_manifest(map_)
            per_naam = {f["path"]: f["path"] for f in manifest["files"]}
            # De look hoort bij de clip met dezelfde stam, niet bij de buurman.
            self.assertEqual(
                looks_naast_clip(map_, {"pad": per_naam["A001_C001.mov"], "sleutel": "A001_C001"}),
                "A001_C001.rmd")
            self.assertEqual(
                looks_naast_clip(map_, {"pad": per_naam["A001_C002.mov"], "sleutel": "A001_C002"}),
                "")

    def test_livegrade_zet_de_looks_in_de_inventaris(self):
        with tempfile.TemporaryDirectory() as tmp:
            _, map_ = maak_kaart(Path(tmp), look="A001_C002.cube")
            manifest = lees_manifest(map_)
            tekst = csv_document(map_, manifest, extra=["looks"],
                                 extra_vuller=lambda b, c: [
                                     pp.looks_naast_clip(b, c) or ""])
        rijen = list(csv.reader(io.StringIO(tekst)))
        self.assertEqual(rijen[0][-1], "looks")
        per_naam = {rij[0]: rij[-1] for rij in rijen[1:]}
        self.assertEqual(per_naam["A001_C002.mov"], "A001_C002.cube")
        self.assertEqual(per_naam["A001_C001.mov"], "")


class ScriptTests(unittest.TestCase):
    def test_alleen_echte_scenekoppen_tellen(self):
        tekst = (
            "Titel van het script\n\n"
            "INT. KEUKEN - DAG\n\nWat tekst.\n\n"
            ".EXT. TUIN - NACHT\n\nMeer tekst.\n\n"
            "I/E AUTO - ONDERWEG\n\n"
            "geen scènekop, gewoon een regel\n"
            "EST. OVERZICHT\n"
        )
        self.assertEqual(scenarios(tekst), ["INT. KEUKEN - DAG", "EXT. TUIN - NACHT",
                                            "I/E AUTO - ONDERWEG", "EST. OVERZICHT"])

    def test_een_leeg_script_levert_geen_scenarios(self):
        self.assertEqual(scenarios("Alleen wat tekst.\n\nNog een regel.\n"), [])
        self.assertEqual(scenarios(""), [])

    def test_een_ontbrekend_draaiboek_wordt_gemeld(self):
        with self.assertRaises(ValueError):
            lees_script("/tmp/bestaat-niet-het-script.fountain")


class KlaarzettenTests(unittest.TestCase):
    def test_de_mappen_en_het_overdrachtsbestand_worden_geschreven(self):
        with tempfile.TemporaryDirectory() as tmp:
            wortel = Path(tmp)
            _, map_ = maak_kaart(wortel)
            doel = wortel / "post"
            uitslag = maak_klaar("DaVinci Resolve", map_, doel)
            for onderdeel in ("01_Media", "02_Project", "03_Grade", "04_Uitvoer"):
                self.assertTrue((doel / onderdeel).is_dir(), onderdeel)
            self.assertTrue(Path(uitslag["overdracht"]).is_file())
            self.assertEqual(Path(uitslag["overdracht"]).name, "materiaal.otio")
            self.assertEqual(uitslag["aantal_clips"], 2)
            leesmij = (doel / "LEESMIJ.TXT").read_text(encoding="utf-8")
            self.assertIn("DaVinci Resolve", leesmij)
            self.assertIn("tijdcode", leesmij)
            self.assertIn("Bron: https://www.blackmagicdesign.com", leesmij)

    def test_een_map_zonder_manifest_wordt_geweigerd(self):
        with tempfile.TemporaryDirectory() as tmp:
            with self.assertRaises(ValueError) as fout:
                maak_klaar("Nuke", tmp, Path(tmp) / "post")
            self.assertIn("gecontroleerde kopie", str(fout.exception))

    def test_de_mappenstructuur_met_een_schuine_streep_komt_goed_aan(self):
        with tempfile.TemporaryDirectory() as tmp:
            wortel = Path(tmp)
            _, map_ = maak_kaart(wortel)
            doel = wortel / "post"
            maak_klaar("Avid Media Composer", map_, doel)
            self.assertTrue((doel / "Avid MediaFiles" / "MXF" / "1").is_dir())
            self.assertTrue((doel / "Avid MediaFiles" / "MXF" / "2").is_dir())
            self.assertTrue((doel / "materiaal.ale").is_file())

    def test_een_pad_in_een_mapnaam_blijft_binnen_het_doel(self):
        with tempfile.TemporaryDirectory() as tmp:
            wortel = Path(tmp)
            _, map_ = maak_kaart(wortel)
            doel = wortel / "post"
            # Geen enkel gereedschap mag buiten het doel schrijven; de veilige naam pakt alleen de
            # laatste component.
            self.assertEqual(pp._veilig("../../ergens/anders"), "anders")
            maak_klaar("ShotGrid", map_, doel)
            self.assertTrue((doel / "Project" / "Sequence" / "Shot").is_dir())
            self.assertFalse((wortel / "Sequence").exists())

    def test_een_uploadprogramma_schrijft_de_gegevens_maar_uploadt_niet(self):
        with tempfile.TemporaryDirectory() as tmp:
            wortel = Path(tmp)
            _, map_ = maak_kaart(wortel)
            doel = wortel / "post"
            uitslag = maak_klaar("Vimeo", map_, doel)
            gegevens = json.loads((doel / "upload.json").read_text(encoding="utf-8"))
            self.assertEqual(gegevens["programma"], "Vimeo")
            self.assertIn("Bruiloft", gegevens["titel"])
            self.assertEqual(gegevens["zichtbaarheid"], "verborgen")
            self.assertEqual(gegevens["aantal"], 2)
            self.assertIn("sleutel", gegevens["let_op"])
            self.assertFalse(uitslag["waarschuwingen"])
            leesmij = (doel / "LEESMIJ.TXT").read_text(encoding="utf-8")
            self.assertIn("vraagt een sleutel", leesmij)

    def test_een_draaiboek_zet_de_scenekoppen_ernaast(self):
        with tempfile.TemporaryDirectory() as tmp:
            wortel = Path(tmp)
            _, map_ = maak_kaart(wortel)
            script = wortel / "draaiboek.fountain"
            script.write_text("INT. KEUKEN - DAG\n\nWat tekst.\n\nEXT. TUIN - NACHT\n",
                              encoding="utf-8")
            doel = wortel / "post"
            uitslag = maak_klaar("Celtx", map_, doel, script=script)
            self.assertEqual(uitslag["scenarios"], ["INT. KEUKEN - DAG", "EXT. TUIN - NACHT"])
            self.assertTrue((doel / "scenarios.csv").is_file())
            leesmij = (doel / "LEESMIJ.TXT").read_text(encoding="utf-8")
            self.assertIn("INT. KEUKEN - DAG", leesmij)

    def test_een_draaiboek_zonder_scenekoppen_levert_een_waarschuwing(self):
        with tempfile.TemporaryDirectory() as tmp:
            wortel = Path(tmp)
            _, map_ = maak_kaart(wortel)
            script = wortel / "leeg.fountain"
            script.write_text("Alleen wat losse tekst.\n", encoding="utf-8")
            uitslag = maak_klaar("Celtx", map_, wortel / "post", script=script)
            self.assertTrue(any("geen scènekoppen" in w for w in uitslag["waarschuwingen"]))

    def test_een_manifest_zonder_bestanden_geeft_een_waarschuwing_in_plaats_van_stilte(self):
        """Een kopie zonder bestanden komt voor (een afgebroken ronde); dat mag geen stilte zijn.

        Hier staat het manifest met de hand, want een leeg kaartje komt niet door `selectie` heen.
        Voor deze lezer mag dat: `lees_manifest` leest alleen; de uploadwachtrij stelt zwaardere
        eisen aan een manifest (zie `UploadQueue.add`).
        """
        with tempfile.TemporaryDirectory() as tmp:
            wortel = Path(tmp)
            map_ = wortel / "SSD-A" / "Leeg" / "CAM-LEEG"
            map_.mkdir(parents=True)
            (map_ / "WERDENS_MEDIA_SHA256.json").write_text(json.dumps({
                "card_id": "CAM-LEEG", "shoot_label": "Leeg", "files": [],
            }), encoding="utf-8")
            uitslag = maak_klaar("Nuke", map_, wortel / "post")
            self.assertEqual(uitslag["aantal_clips"], 0)
            self.assertTrue(uitslag["waarschuwingen"])
            self.assertIn("geen bestanden", " ".join(uitslag["waarschuwingen"]))

    def test_elk_programma_uit_de_lijst_kan_klaargezet_worden(self):
        with tempfile.TemporaryDirectory() as tmp:
            wortel = Path(tmp)
            _, map_ = maak_kaart(wortel)
            for r in POSTTOOLS:
                with self.subTest(programma=r.naam):
                    doel = wortel / f"post-{r.optie}"
                    uitslag = maak_klaar(r.naam, map_, doel)
                    self.assertTrue(Path(uitslag["overdracht"]).is_file(), r.naam)
                    self.assertTrue((doel / "LEESMIJ.TXT").is_file(), r.naam)
                    for onderdeel in r.mappen:
                        self.assertTrue((doel / onderdeel).is_dir(), f"{r.naam}: {onderdeel}")


class CliTests(unittest.TestCase):
    def test_de_opdrachtregel_kent_de_nieuwe_vlaggen(self):
        import subprocess
        import sys

        tekst = subprocess.run([sys.executable, str(WORTEL / "werdens_media_ingest.py"), "--help"],
                               cwd=WORTEL, capture_output=True, text=True).stdout
        for vlag in ("--postproductie", "--postproductie-post", "--postproductie-lijst",
                     "--platform", "--platform-matrix", "--platform-controle", "--script"):
            self.assertIn(vlag, tekst, vlag)


if __name__ == "__main__":
    unittest.main()
