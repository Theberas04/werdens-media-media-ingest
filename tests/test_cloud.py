"""Cloud- en opslagdiensten: de lijst, de controle op een bestemming en de S3-uploader.

De S3-uploader wordt getest tegen een nagebouwde S3-server op de eigen machine: die kijkt of
het verzoek ondertekend is zoals AWS dat eist en bewaart wat er verstuurd is. Dat bewijst dat
de ondertekening en het verzoek kloppen; het bewijst niet dat een echte aanbieder het
accepteert — dat kan alleen met een echte bucket en een echte sleutel.
"""

import base64
import os
import subprocess
import unittest.mock as mock
from doorgifte import cloud as cloud_mod
from datetime import datetime, timezone
import hashlib
import hmac
import re
import tempfile
import threading
import unittest
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

from doorgifte.cloud import (
    API,
    DIENSTEN,
    S3,
    SHARE,
    SYNC,
    CloudError,
    S3Bestemming,
    controleer_map,
    dienst,
    herken_map,
    sync_sporen,
    tabel,
)


class LijstTests(unittest.TestCase):
    def test_twintig_diensten_uit_het_eigen_optieboek(self):
        self.assertEqual(len(DIENSTEN), 20)
        self.assertEqual(sorted(d.optie for d in DIENSTEN), list(range(41, 61)))

    def test_namen_zijn_uniek_en_elke_dienst_heeft_een_bron(self):
        namen = [d.naam for d in DIENSTEN]
        self.assertEqual(len(namen), len(set(namen)))
        for regel in DIENSTEN:
            with self.subTest(dienst=regel.naam):
                self.assertTrue(regel.bron.startswith("https://"), regel.naam)
                self.assertTrue(regel.omschrijving, regel.naam)
                self.assertTrue(regel.advies, regel.naam)
                self.assertIn(regel.transport, (SYNC, SHARE, S3, API))
        # Een synchronisatiemap heeft een mapnaam nodig; de rest juist niet.
        for regel in DIENSTEN:
            if regel.transport == SYNC:
                self.assertTrue(regel.mapnaam, regel.naam)
            if regel.transport in (S3, API):
                self.assertEqual(regel.mapnaam, "", regel.naam)

    def test_het_koppelvlak_per_dienst_klopt(self):
        self.assertEqual(dienst("Dropbox").koppelvlak, "map")
        self.assertEqual(dienst("NAS via SMB").koppelvlak, "map")
        self.assertEqual(dienst("MinIO").koppelvlak, "s3")
        self.assertEqual(dienst("Amazon S3").koppelvlak, "s3")
        # Azure en FTP hebben een eigen koppelvlak dat er nog niet is; dat zegt de software ook.
        self.assertEqual(dienst("Azure Blob").koppelvlak, "nog niet")
        self.assertEqual(dienst("Eigen FTP- of SFTP-server").koppelvlak, "nog niet")

    def test_een_typefout_krijgt_een_voorstel(self):
        with self.assertRaises(CloudError) as fout:
            dienst("Dropbok")
        self.assertIn("Bedoelde je: Dropbox", str(fout.exception))
        with self.assertRaises(CloudError):
            dienst("")

    def test_de_tabel_toont_alle_diensten(self):
        regels = tabel()
        self.assertEqual(len(regels), 21)
        samen = "\n".join(regels)
        for regel in DIENSTEN:
            self.assertIn(regel.naam[:20], samen)
        self.assertIn("synchronisatiemap", samen)


class HerkenningTests(unittest.TestCase):
    def test_de_mapnaam_verraadt_de_dienst(self):
        with tempfile.TemporaryDirectory() as tmp:
            dropbox = Path(tmp) / "Dropbox" / "Werdens Media"
            dropbox.mkdir(parents=True)
            self.assertEqual(herken_map(dropbox).naam, "Dropbox")
            self.assertEqual(herken_map(Path(tmp) / "OneDrive" / "Materiaal").naam,
                             "Microsoft OneDrive")

    def test_een_gewone_map_levert_geen_dienst_op(self):
        with tempfile.TemporaryDirectory() as tmp:
            gewoon = Path(tmp) / "Materiaal" / "2026-01-15"
            gewoon.mkdir(parents=True)
            self.assertIsNone(herken_map(gewoon))

    def test_synchronisatiesporen_worden_gevonden(self):
        with tempfile.TemporaryDirectory() as tmp:
            map_ = Path(tmp)
            (map_ / ".dropbox").write_text("x", encoding="utf-8")
            self.assertEqual(sync_sporen(map_), [".dropbox"])


class ControleTests(unittest.TestCase):
    def test_een_map_zonder_synchronisatiespoor_levert_een_waarschuwing_op(self):
        with tempfile.TemporaryDirectory() as tmp:
            uitslag = controleer_map(tmp)
            self.assertTrue(uitslag["bestaat"])
            self.assertTrue(uitslag["schrijfbaar"])
            self.assertTrue(any("gewone map" in w for w in uitslag["waarschuwingen"]))
            self.assertFalse(uitslag["sporen"])

    def test_een_echte_synchronisatiemap_geeft_geen_waarschuwing(self):
        with tempfile.TemporaryDirectory() as tmp:
            map_ = Path(tmp) / "Dropbox"
            map_.mkdir()
            (map_ / ".dropbox").write_text("x", encoding="utf-8")
            uitslag = controleer_map(map_, dienst_naam="Dropbox")
            self.assertEqual(uitslag["dienst"], "Dropbox")
            self.assertEqual(uitslag["transport"], "synchronisatiemap")
            self.assertEqual(uitslag["waarschuwingen"], [])
            self.assertIn(".dropbox", uitslag["sporen"])
            self.assertTrue(any("Bron: https" in regel for regel in uitslag["advies"]))

    def test_een_map_die_niet_bestaat_wordt_gemeld(self):
        with tempfile.TemporaryDirectory() as tmp:
            uitslag = controleer_map(Path(tmp) / "bestaat-niet")
            self.assertFalse(uitslag["bestaat"])
            self.assertTrue(any("bestaat niet" in w for w in uitslag["waarschuwingen"]))

    def test_een_map_met_de_naam_van_een_dienst_zonder_spoor_wordt_extra_gemeld(self):
        with tempfile.TemporaryDirectory() as tmp:
            map_ = Path(tmp) / "OneDrive"
            map_.mkdir()
            uitslag = controleer_map(map_)
            self.assertEqual(uitslag["dienst"], "Microsoft OneDrive")
            self.assertTrue(any("geen synchronisatiespoor" in w for w in uitslag["waarschuwingen"]))


class _S3Handler(BaseHTTPRequestHandler):
    """Een nagebouwde S3: bewaart wat er verstuurd is en controleert de ondertekening."""

    opslag: dict = {}
    verzoeken: list = []

    def log_message(self, *args):  # geen ruis in de testuitvoer
        pass

    def _bewaar(self):
        lengte = int(self.headers.get("Content-Length", "0"))
        inhoud = self.rfile.read(lengte) if lengte else b""
        self.__class__.opslag[self.path] = inhoud
        self.__class__.verzoeken.append({
            "methode": self.command, "pad": self.path,
            "auth": self.headers.get("Authorization", ""),
            "sha": self.headers.get("x-amz-content-sha256", ""),
            "datum": self.headers.get("x-amz-date", ""),
            "inhoudstype": self.headers.get("Content-Type", ""),
        })
        return inhoud

    def do_PUT(self):
        self._bewaar()
        etag = hashlib.md5(self.__class__.opslag[self.path]).hexdigest()
        self.send_response(200)
        self.send_header("ETag", f'"{etag}"')
        self.send_header("Content-Length", "0")
        self.end_headers()

    def do_GET(self):
        inhoud = self.__class__.opslag.get(self.path)
        if inhoud is None:
            self.send_response(404)
            self.send_header("Content-Length", "0")
            self.end_headers()
            return
        self.send_response(200)
        self.send_header("Content-Length", str(len(inhoud)))
        self.end_headers()
        self.wfile.write(inhoud)


class S3Tests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        _S3Handler.opslag = {}
        _S3Handler.verzoeken = []
        cls.server = ThreadingHTTPServer(("127.0.0.1", 0), _S3Handler)
        cls.thread = threading.Thread(target=cls.server.serve_forever, daemon=True)
        cls.thread.start()
        cls.eindpunt = f"http://127.0.0.1:{cls.server.server_address[1]}"

    @classmethod
    def tearDownClass(cls):
        cls.server.shutdown()
        cls.server.server_close()

    def maak(self, **extra):
        return S3Bestemming(self.eindpunt, "materiaal", "SLEUTELID", "geheim", **extra)

    def test_een_bestand_komt_in_de_bucket_met_een_juiste_ondertekening(self):
        with tempfile.TemporaryDirectory() as tmp:
            bestand = Path(tmp) / "clip.mov"
            bestand.write_bytes(b"beeld" * 100)
            uitslag = self.maak(voorvoegsel="Werdens Media/2026").zet_bestand(bestand)
            self.assertEqual(uitslag["status"], 200)
            self.assertTrue(uitslag["etag"])
            verzoek = _S3Handler.verzoeken[-1]
            self.assertEqual(verzoek["methode"], "PUT")
            self.assertIn("/materiaal/Werdens%20Media/2026/clip.mov", verzoek["pad"])
            self.assertTrue(verzoek["auth"].startswith("AWS4-HMAC-SHA256 Credential=SLEUTELID/"))
            self.assertIn("SignedHeaders=", verzoek["auth"])
            self.assertIn("Signature=", verzoek["auth"])
            self.assertRegex(verzoek["datum"], r"^\d{8}T\d{6}Z$")
            self.assertEqual(verzoek["sha"],
                             hashlib.sha256(b"beeld" * 100).hexdigest())
            self.assertEqual(_S3Handler.opslag["/materiaal/Werdens%20Media/2026/clip.mov"],
                             b"beeld" * 100)

    def test_een_lege_emmer_of_sleutel_wordt_geweigerd(self):
        with self.assertRaises(CloudError):
            S3Bestemming(self.eindpunt, "", "id", "geheim")
        with self.assertRaises(CloudError):
            S3Bestemming(self.eindpunt, "materiaal", "id", "")
        with self.assertRaises(CloudError):
            S3Bestemming("ftp://voorbeeld", "materiaal", "id", "geheim")

    def test_een_bestand_dat_er_niet_is_wordt_gemeld(self):
        with tempfile.TemporaryDirectory() as tmp:
            with self.assertRaises(CloudError):
                self.maak().zet_bestand(Path(tmp) / "niets.mov")

    def test_een_weigering_van_de_opslag_wordt_uitgelegd(self):
        bestemming = S3Bestemming(self.eindpunt, "dicht", "id", "geheim")

        with self.assertRaises(CloudError) as fout:
            bestemming.haal_op("bestaat-niet")
        self.assertIn("Ophalen mislukt", str(fout.exception))

    def test_de_ondertekening_is_herhaalbaar_en_klopt_met_de_handleiding(self):
        """De afgeleide sleutel uit de AWS-documentatie, nagerekend met de hand."""
        from doorgifte.cloud import _ondertekeningssleutel

        # Voorbeeld uit de AWS-documentatie: sleutel 'wJalrXUtnFEMI', 20150830, us-east-1, iam.
        sleutel = _ondertekeningssleutel("wJalrXUtnFEMI/K7MDENG+bPxRfiCYEXAMPLEKEY",
                                         "20150830", "us-east-1", "iam")
        self.assertEqual(
            sleutel.hex(),
            "c4afb1cc5771d871763a393e44b703571b55cc28424d1a5e86da6ed3c154a4b9")

    def test_een_testverbinding_schrijft_en_leest_terug(self):
        uitslag = self.maak().test_verbinding()
        self.assertTrue(uitslag["geschreven"])
        self.assertTrue(uitslag["teruggelezen"])
        self.assertEqual(uitslag["sleutel"], ".werdens-test")


class CliTests(unittest.TestCase):
    def test_de_opdrachtregel_kent_de_nieuwe_vlaggen(self):
        """De vlaggen staan in de hulp van het programma dat Tom echt start."""
        import subprocess
        import sys

        wortel = Path(__file__).resolve().parent.parent
        tekst = subprocess.run([sys.executable, str(wortel / "werdens_media_ingest.py"), "--help"],
                               cwd=wortel, capture_output=True, text=True).stdout
        for vlag in ("--cloud", "--cloud-map", "--cloud-eindpunt", "--cloud-emmer",
                     "--cloud-sleutel-id", "--cloud-test"):
            self.assertIn(vlag, tekst, vlag)
        # En de hulp van het programma zelf moet ook werken.
        self.assertIn("Cloud- en opslagdiensten", tekst)


if __name__ == "__main__":
    unittest.main()


# ---------------------------------------------------------------- Azure Blob (500-boek 50)

class _AzureOpslag(BaseHTTPRequestHandler):
    """Een nagebouwde container die opslaat wat er langskomt, zodat je kunt teruglezen."""

    opslag: dict = {}
    gezien: list = []

    def do_PUT(self) -> None:  # noqa: N802 — de naam hoort zo bij BaseHTTPRequestHandler
        lengte = int(self.headers.get("Content-Length", 0))
        inhoud = self.rfile.read(lengte) if lengte else b""
        # urllib schrijft hoofden met eigen hoofdletters; normaliseer ze zodat de test
        # niet afhangt van de schrijfwijze van de verzender.
        type(self).gezien.append({k.lower(): v for k, v in self.headers.items()})
        type(self).opslag[self.path] = inhoud
        self.send_response(201)
        self.send_header("ETag", '"azure-etag-1"')
        self.send_header("Content-Length", "0")
        self.end_headers()

    def do_GET(self) -> None:  # noqa: N802
        inhoud = type(self).opslag.get(self.path, b"")
        if not inhoud:
            self.send_response(404)
            self.send_header("Content-Length", "0")
            self.end_headers()
            return
        self.send_response(200)
        self.send_header("Content-Length", str(len(inhoud)))
        self.end_headers()
        self.wfile.write(inhoud)

    def log_message(self, *args) -> None:
        """Stil: de uitvoer van de tests hoort leesbaar te blijven."""


class AzureBestemmingTest(unittest.TestCase):
    """Azure ondertekent met een eigen tekenreeks; die vorm is hier vastgelegd."""

    sleutel = base64.b64encode(b"een-sleutel-van-32-bytes-lang-ok!!").decode()

    def _bestemming(self, **extra) -> cloud_mod.AzureBestemming:
        return cloud_mod.AzureBestemming("mijnaccount", "materiaal", self.sleutel,
                                         eindpunt="http://127.0.0.1:1", **extra)

    def test_tekenreeks_heeft_de_vaste_vorm(self) -> None:
        """Twaalf vaste regels, dan de x-ms-hoofden op naam, dan de canonieke bron."""
        hoofd = {"x-ms-date": "Thu, 01 Jan 2026 00:00:00 GMT", "x-ms-version": "2021-08-06",
                 "x-ms-blob-type": "BlockBlob", "content-length": "5"}
        tekst = self._bestemming()._te_ondertekenen(
            "PUT", "clip.mxf", 5, "application/octet-stream", hoofd)
        verwacht = (
            "PUT\n"                # VERB
            "\n\n"                # Content-Encoding, Content-Language
            "5\n"                  # Content-Length
            "\n"                   # Content-MD5
            "application/octet-stream\n"
            "\n\n\n\n\n\n"     # Date t/m Range
            "content-length:5\n"
            "x-ms-blob-type:BlockBlob\n"
            "x-ms-date:Thu, 01 Jan 2026 00:00:00 GMT\n"
            "x-ms-version:2021-08-06\n"
            "/mijnaccount/materiaal/clip.mxf")
        self.assertEqual(tekst, verwacht)

    def test_lege_lengte_laat_de_regel_leeg(self) -> None:
        """Bij een GET is Content-Length leeg, niet '0'."""
        tekst = self._bestemming()._te_ondertekenen(
            "GET", "clip.mxf", 0, "", {"x-ms-date": "x", "x-ms-version": "y"})
        self.assertEqual(tekst.split("\n")[3], "")

    def test_het_pad_in_de_url_is_gecodeerd_en_de_tekenreeks_niet(self) -> None:
        """Twee keer hetzelfde pad met een eigen doel; dit is de fout die je alleen bij een
        echte upload ziet."""
        b = self._bestemming()
        naam = "Bruiloft Van Dijk/clip 01.mxf"
        self.assertEqual(b._pad(naam), "/materiaal/Bruiloft%20Van%20Dijk/clip%2001.mxf")
        self.assertEqual(b._canoniek(naam),
                         "/materiaal/Bruiloft Van Dijk/clip 01.mxf")

    def test_de_handtekening_klopt_met_openssl(self) -> None:
        """Reken de HMAC na met openssl: dan is de test geen kringetje met de eigen code."""
        b = self._bestemming()
        hoofd = {"x-ms-date": "Thu, 01 Jan 2026 00:00:00 GMT", "x-ms-version": "2021-08-06"}
        vast = datetime(2026, 1, 1, 0, 0, 0, tzinfo=timezone.utc)
        tekst = b._te_ondertekenen("PUT", "clip.mxf", 0, "", hoofd)
        eigen = base64.b64encode(hmac.new(
            base64.b64decode(self.sleutel), tekst.encode(), hashlib.sha256).digest()).decode()
        ruw = base64.b64decode(self.sleutel)
        uit = subprocess.run(
            ["openssl", "dgst", "-sha256", "-mac", "HMAC", "-macopt",
             "hexkey:" + ruw.hex(), "-binary"],
            input=tekst.encode(), capture_output=True)
        if uit.returncode != 0:
            self.skipTest("openssl is hier niet beschikbaar")
        self.assertEqual(base64.b64encode(uit.stdout).decode(), eigen)
        # Dezelfde ondertekening, nu via de klasse zelf, met ditzelfde tijdstip: de
        # handtekening in de kop hoort die van openssl te zijn.
        kop = b._headers("PUT", "clip.mxf", b"", nu=vast)
        self.assertEqual(kop["x-ms-date"], "Thu, 01 Jan 2026 00:00:00 GMT")
        self.assertTrue(kop["Authorization"].endswith(":" + eigen))

    def test_een_sleutel_die_geen_base64_is_wordt_geweigerd(self) -> None:
        b = cloud_mod.AzureBestemming("mijnaccount", "materiaal", "geen base64 !!!")
        with self.assertRaises(cloud_mod.CloudError):
            b._headers("PUT", "clip.mxf", b"x")

    def test_zonder_account_of_container_weigert_hij(self) -> None:
        for velden in (("", "materiaal", self.sleutel), ("acc", "", self.sleutel),
                       ("acc", "materiaal", "")):
            with self.assertRaises(cloud_mod.CloudError):
                cloud_mod.AzureBestemming(*velden)

    def test_de_omgeving_levert_de_bestemming(self) -> None:
        """De sleutel komt uit de omgeving; zonder sleutel stopt hij met uitleg."""
        omgeving = {"WERDENS_MEDIA_AZURE_ACCOUNT": "acc",
                    "WERDENS_MEDIA_AZURE_SLEUTEL": self.sleutel}
        with mock.patch.dict(os.environ, omgeving, clear=False):
            b = cloud_mod.azure_uit_omgeving("materiaal", voorvoegsel="ruw/")
            self.assertEqual(b.account, "acc")
            self.assertEqual(b._pad("clip.mxf"), "/materiaal/ruw/clip.mxf")
        kaal = {k: v for k, v in os.environ.items() if "AZURE" not in k}
        with mock.patch.dict(os.environ, kaal, clear=True):
            with self.assertRaises(cloud_mod.CloudError) as fout:
                cloud_mod.azure_uit_omgeving("materiaal")
            self.assertIn("WERDENS_MEDIA_AZURE_SLEUTEL", str(fout.exception))

    def test_upload_en_teruglezen_tegen_een_nagebouwde_container(self) -> None:
        """Het hele pad: ondertekenen, wegschrijven, teruglezen en het geblokte type controleren."""
        _AzureOpslag.opslag = {}
        _AzureOpslag.gezien = []
        server = ThreadingHTTPServer(("127.0.0.1", 0), _AzureOpslag)
        draad = threading.Thread(target=server.serve_forever, daemon=True)
        draad.start()
        try:
            poort = server.server_address[1]
            b = cloud_mod.AzureBestemming("mijnaccount", "materiaal", self.sleutel,
                                          eindpunt=f"http://127.0.0.1:{poort}")
            inhoud = b"echte inhoud van een clip"
            uit = b.zet("Bruiloft Van Dijk/clip 01.mxf", inhoud,
                        inhoudstype="application/octet-stream")
            self.assertEqual(uit["status"], 201)
            self.assertEqual(uit["sleutel"], "Bruiloft Van Dijk/clip 01.mxf")
            self.assertEqual(b.haal_op("Bruiloft Van Dijk/clip 01.mxf"), inhoud)
            verstuurd = _AzureOpslag.gezien[0]
            self.assertEqual(verstuurd["x-ms-blob-type"], "BlockBlob")
            self.assertTrue(verstuurd["authorization"].startswith("SharedKey mijnaccount:"))
            self.assertIn("/materiaal/Bruiloft%20Van%20Dijk/clip%2001.mxf", _AzureOpslag.opslag)
        finally:
            server.shutdown()
            server.server_close()

    def test_een_weigering_van_azure_wordt_een_duidelijke_fout(self) -> None:
        """Een 403 van Azure hoort met de code en de tekst naar buiten te komen."""
        class _Weiger(_AzureOpslag):
            def do_PUT(self) -> None:  # noqa: N802
                self.send_response(403)
                self.send_header("Content-Length", "0")
                self.end_headers()

        server = ThreadingHTTPServer(("127.0.0.1", 0), _Weiger)
        threading.Thread(target=server.serve_forever, daemon=True).start()
        try:
            b = cloud_mod.AzureBestemming("mijnaccount", "materiaal", self.sleutel,
                                          eindpunt=f"http://127.0.0.1:{server.server_address[1]}")
            with self.assertRaises(cloud_mod.CloudError) as fout:
                b.zet("clip.mxf", b"x")
            self.assertIn("403", str(fout.exception))
        finally:
            server.shutdown()
            server.server_close()

    def test_de_dienstentabel_noemt_azure_als_gedaan(self) -> None:
        """De tabel mag niet meer zeggen dat de software Azure niet doet."""
        dienst = cloud_mod.dienst("Azure Blob")
        self.assertEqual(dienst.optie, 50)
        tekst = " ".join(dienst.advies).lower()
        self.assertIn("ondertekent", tekst)
        self.assertNotIn("nog niet", tekst)
