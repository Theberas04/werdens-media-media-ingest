"""Tests voor de overdrachtsdiensten (500-boek 59, 74 en 75).

De FTP-weg wordt tegen een **echte** verbinding bewezen: hieronder staat een
minimale FTP-server met `socket` op 127.0.0.1, en `ftplib` praat daar echt mee.
Vimeo en YouTube worden tegen nagebouwde HTTP-servers op 127.0.0.1 getoetst; de
SFTP-weg met een nagebootste `runner`.
"""
from __future__ import annotations

import json
import os
import socket
import subprocess
import tempfile
import threading
import unittest
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

from doorgifte import overdracht_diensten as overdracht
# --------------------------------------------------------------------------
# een minimale FTP-server met socket, net genoeg voor ftplib
# --------------------------------------------------------------------------

def _schoon(pad: str) -> str:
    """Maak van een FTP-pad een genormaliseerd pad met één schuine streep vooraan."""
    delen: list[str] = []
    for stuk in pad.split("/"):
        if stuk in ("", "."):
            continue
        if stuk == "..":
            if delen:
                delen.pop()
        else:
            delen.append(stuk)
    return "/" + "/".join(delen)


class KleineFtpServer:
    """Een FTP-server op 127.0.0.1 die USER/PASS/PWD/CWD/TYPE/PASV/STOR/QUIT aankan.

    Daarnaast MKD/RETR/DELE, zodat de client mappen kan aanmaken, een bestand
    kan teruglezen en kan opruimen. Wat er werkelijk over de lijn binnenkomt,
    staat in `bestanden`; dat is het bewijs dat de overdracht echt plaatsvond.
    """

    def __init__(self) -> None:
        self.mappen: set[str] = {"/"}
        self.bestanden: dict[str, bytes] = {}
        self._stop = False
        self.socket = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        self.socket.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        self.socket.bind(("127.0.0.1", 0))
        self.socket.listen(5)
        self.poort = self.socket.getsockname()[1]
        self.thread = threading.Thread(target=self._lus, daemon=True)

    def start(self) -> None:
        self.thread.start()

    def stop(self) -> None:
        self._stop = True
        try:
            self.socket.close()
        except OSError:
            pass

    def _lus(self) -> None:
        while not self._stop:
            try:
                verbinding, _ = self.socket.accept()
            except OSError:
                break
            threading.Thread(target=self._behandel, args=(verbinding,), daemon=True).start()

    def _behandel(self, verbinding: socket.socket) -> None:
        toestand: dict = {"cwd": "/", "data": None}
        lezer = verbinding.makefile("rb")

        def stuur(tekst: str) -> None:
            verbinding.sendall((tekst + "\r\n").encode("latin1"))

        def open_data():
            verbinding_data, _ = toestand["data"].accept()
            toestand["data"].close()
            return verbinding_data

        stuur("220 welkom")
        while True:
            regel = lezer.readline()
            if not regel:
                break
            stukken = regel.decode("latin1").rstrip("\r\n").split(" ", 1)
            cmd = stukken[0].upper()
            arg = stukken[1] if len(stukken) > 1 else ""
            if cmd == "USER":
                stuur("331 geef wachtwoord")
            elif cmd == "PASS":
                stuur("230 ingelogd")
            elif cmd == "PWD":
                stuur(f'257 "{toestand["cwd"]}"')
            elif cmd == "TYPE":
                stuur("200 type gezet")
            elif cmd == "PASV":
                luister = socket.socket()
                luister.bind(("127.0.0.1", 0))
                luister.listen(1)
                toestand["data"] = luister
                poort = luister.getsockname()[1]
                stuur(f"227 activeer datakanaal (127,0,0,1,{poort >> 8},{poort & 255})")
            elif cmd == "CWD":
                nieuw = _schoon(arg if arg.startswith("/") else f'{toestand["cwd"]}/{arg}')
                if nieuw in self.mappen:
                    toestand["cwd"] = nieuw
                    stuur("250 map gewisseld")
                else:
                    stuur("550 map bestaat niet")
            elif cmd == "MKD":
                nieuw = _schoon(arg if arg.startswith("/") else f'{toestand["cwd"]}/{arg}')
                self.mappen.add(nieuw)
                stuur(f'257 "{nieuw}" aangemaakt')
            elif cmd == "STOR":
                doel = _schoon(f'{toestand["cwd"]}/{arg}')
                stuur("150 open datakanaal")
                verbinding_data = open_data()
                inhoud = b""
                while stuk := verbinding_data.recv(65536):
                    inhoud += stuk
                verbinding_data.close()
                self.bestanden[doel] = inhoud
                stuur("226 klaar")
            elif cmd == "RETR":
                doel = _schoon(f'{toestand["cwd"]}/{arg}')
                inhoud = self.bestanden.get(doel)
                if inhoud is None:
                    stuur("550 bestand bestaat niet")
                else:
                    stuur("150 open datakanaal")
                    verbinding_data = open_data()
                    verbinding_data.sendall(inhoud)
                    verbinding_data.close()
                    stuur("226 klaar")
            elif cmd == "DELE":
                self.bestanden.pop(_schoon(f'{toestand["cwd"]}/{arg}'), None)
                stuur("250 verwijderd")
            elif cmd == "QUIT":
                stuur("221 tot ziens")
                break
            else:
                stuur("502 niet ondersteund")
        verbinding.close()


def _dichte_poort() -> int:
    """Een poort waarop niets luistert, om een onbereikbare server na te bootsen."""
    tijdelijk = socket.socket()
    tijdelijk.bind(("127.0.0.1", 0))
    poort = tijdelijk.getsockname()[1]
    tijdelijk.close()
    return poort


class FtpsTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.server = KleineFtpServer()
        cls.server.start()

    @classmethod
    def tearDownClass(cls) -> None:
        cls.server.stop()

    def setUp(self) -> None:
        self.map = Path(tempfile.mkdtemp())

    def test_ftp_plaatst_bestanden_en_maakt_mappen_aan(self) -> None:
        een = self.map / "een.bin"
        twee = self.map / "twee.bin"
        een.write_bytes(b"beeld" * 300)
        twee.write_bytes(b"geluid" * 100)
        uit = overdracht.verzend_naar_ftp(
            "127.0.0.1", "tom", "geheim", "ruis/2026",
            {str(een): "een.bin", str(twee): "twee.bin"}, poort=self.server.poort)

        self.assertEqual(uit["geplaatst"], ["een.bin", "twee.bin"])
        self.assertEqual(uit["gemaakte_mappen"], ["ruis", "2026"])
        self.assertIn("/ruis/2026", self.server.mappen)
        self.assertEqual(self.server.bestanden["/ruis/2026/een.bin"], een.read_bytes())
        self.assertEqual(self.server.bestanden["/ruis/2026/twee.bin"], twee.read_bytes())

    def test_ftp_proef_leest_het_bestand_gelijk_terug(self) -> None:
        uit = overdracht.ftp_proef("127.0.0.1", "tom", "geheim", "proef", poort=self.server.poort)
        self.assertTrue(uit["geschreven"])
        self.assertTrue(uit["teruggelezen"])
        self.assertTrue(uit["opgeruimd"])

    def test_ftp_ruimt_op_als_dat_gevraagd_wordt(self) -> None:
        een = self.map / "een.bin"
        een.write_bytes(b"beeld" * 300)
        uit = overdracht.verzend_naar_ftp(
            "127.0.0.1", "tom", "geheim", "opruim",
            {str(een): "een.bin"}, poort=self.server.poort, opruimen=True)
        self.assertEqual(uit["opgeruimd"], ["een.bin"])
        self.assertNotIn("/opruim/een.bin", self.server.bestanden)

    def test_ftp_meldt_een_onbereikbare_server(self) -> None:
        bestand = self.map / "een.bin"
        bestand.write_bytes(b"x")
        with self.assertRaises(overdracht.DienstFout) as fout:
            overdracht.verzend_naar_ftp(
                "127.0.0.1", "tom", "geheim", "", {str(bestand): "een.bin"},
                poort=_dichte_poort(), timeout=2)
        self.assertIn("Geen verbinding", str(fout.exception))

    def test_ftp_weigert_een_lege_host(self) -> None:
        with self.assertRaises(overdracht.DienstFout):
            overdracht.verzend_naar_ftp("", "tom", "geheim", "", {})


class SftpTest(unittest.TestCase):
    def setUp(self) -> None:
        self.map = Path(tempfile.mkdtemp())

    def test_sftp_gebruikt_de_runner_en_laat_het_wachtwoord_thuis(self) -> None:
        bestand = self.map / "clip.mov"
        bestand.write_bytes(b"beeld")
        vastgelegd: dict = {}

        def nep_runner(opdracht, **kwargs):
            vastgelegd["opdracht"] = opdracht
            vastgelegd["kwargs"] = kwargs
            return subprocess.CompletedProcess(opdracht, 0, b"", b"")

        uit = overdracht.verzend_naar_sftp(
            "server.local", "tom", "GEHEIMWACHTWOORD", "materiaal",
            {str(bestand): "clip.mov"}, runner=nep_runner, vind=lambda _: "/usr/bin/sftp")

        self.assertTrue(uit["beschikbaar"])
        self.assertTrue(uit["verzonden"])
        self.assertIn("/usr/bin/sftp", vastgelegd["opdracht"])
        self.assertIn("tom@server.local", vastgelegd["opdracht"][-1])
        # Het wachtwoord mag nergens op de opdrachtregel staan.
        self.assertNotIn("GEHEIMWACHTWOORD", " ".join(vastgelegd["opdracht"]))
        self.assertIn(b"put", vastgelegd["kwargs"]["input"])
        self.assertIn(b"clip.mov", vastgelegd["kwargs"]["input"])

    def test_sftp_zonder_programma_meldt_dat_eerlijk(self) -> None:
        uit = overdracht.verzend_naar_sftp(
            "server.local", "tom", "x", "m", {}, vind=lambda _: None)
        self.assertFalse(uit["beschikbaar"])
        self.assertFalse(uit["verzonden"])
        self.assertIn("niet gevonden", uit["tekst"])

    def test_sftp_foutcode_wordt_uitgelegd(self) -> None:
        def nep_runner(opdracht, **kwargs):
            return subprocess.CompletedProcess(opdracht, 1, b"", b"toegang geweigerd")

        with self.assertRaises(overdracht.DienstFout) as fout:
            overdracht.verzend_naar_sftp(
                "server.local", "tom", "x", "m", {},
                runner=nep_runner, vind=lambda _: "/usr/bin/sftp")
        self.assertIn("toegang geweigerd", str(fout.exception))


# --------------------------------------------------------------------------
# nagebouwde HTTP-servers voor Vimeo en YouTube
# --------------------------------------------------------------------------

class _VimeoHandler(BaseHTTPRequestHandler):
    aanmaakverzoek: dict = {}
    geplaatst: dict = {}

    def log_message(self, *args) -> None:  # geen ruis in de testuitvoer
        pass

    def do_POST(self) -> None:
        lengte = int(self.headers.get("Content-Length", "0"))
        inhoud = self.rfile.read(lengte) if lengte else b""
        if self.path == "/me/videos":
            type(self).aanmaakverzoek = {
                "auth": self.headers.get("Authorization", ""),
                "body": json.loads(inhoud.decode("utf-8")),
            }
            adres = f"http://127.0.0.1:{self.server.server_address[1]}/upload/abc"
            antwoord = json.dumps({
                "uri": "/videos/123456",
                "upload": {"approach": "post", "upload_link": adres,
                           "form": {"signature": "s3cr3t", "policy": "beleid"}},
            }).encode("utf-8")
            self.send_response(200)
            self.send_header("Content-Type", "application/json")
            self.send_header("Content-Length", str(len(antwoord)))
            self.end_headers()
            self.wfile.write(antwoord)
        elif self.path == "/upload/abc":
            type(self).geplaatst = {"body": inhoud}
            self.send_response(200)
            self.send_header("Content-Length", "0")
            self.end_headers()
        else:
            self.send_response(404)
            self.send_header("Content-Length", "0")
            self.end_headers()


class VimeoTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        _VimeoHandler.aanmaakverzoek = {}
        _VimeoHandler.geplaatst = {}
        cls.server = ThreadingHTTPServer(("127.0.0.1", 0), _VimeoHandler)
        cls.thread = threading.Thread(target=cls.server.serve_forever, daemon=True)
        cls.thread.start()
        cls.eindpunt = f"http://127.0.0.1:{cls.server.server_address[1]}"

    @classmethod
    def tearDownClass(cls) -> None:
        cls.server.shutdown()
        cls.server.server_close()

    def test_vimeo_stuurt_de_bytes_naar_het_uploadadres(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            bestand = Path(tmp) / "preview.mov"
            inhoud = b"beeld" * 500
            bestand.write_bytes(inhoud)

            uit = overdracht.upload_naar_vimeo(bestand, sleutel="TESTTOKEN",
                                               eindpunt=self.eindpunt)

            self.assertEqual(uit["status"], 200)
            self.assertEqual(uit["uri"], "/videos/123456")
            self.assertEqual(uit["grootte"], len(inhoud))
            self.assertEqual(_VimeoHandler.aanmaakverzoek["auth"], "bearer TESTTOKEN")
            self.assertEqual(_VimeoHandler.aanmaakverzoek["body"]["upload"]["size"], len(inhoud))
            self.assertIn(inhoud, _VimeoHandler.geplaatst["body"])
            # De formuliervelden uit het antwoord gaan mee in het uploadverzoek.
            self.assertIn(b"s3cr3t", _VimeoHandler.geplaatst["body"])

    def test_vimeo_zonder_sleutel_stopt_met_uitleg(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            bestand = Path(tmp) / "a.mov"
            bestand.write_bytes(b"x")
            with self.assertRaises(overdracht.DienstFout) as fout:
                overdracht.upload_naar_vimeo(bestand, sleutel="", eindpunt=self.eindpunt)
            self.assertIn("VIMEO_ACCESS_TOKEN", str(fout.exception))

    def test_vimeo_haalt_de_sleutel_uit_de_omgeving(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            bestand = Path(tmp) / "a.mov"
            bestand.write_bytes(b"beeld")
            os.environ["VIMEO_ACCESS_TOKEN"] = "UITOMGEVING"
            try:
                uit = overdracht.upload_naar_vimeo(bestand, eindpunt=self.eindpunt)
            finally:
                os.environ.pop("VIMEO_ACCESS_TOKEN", None)
            self.assertEqual(uit["status"], 200)
            self.assertEqual(_VimeoHandler.aanmaakverzoek["auth"], "bearer UITOMGEVING")


class _YouTubeHandler(BaseHTTPRequestHandler):
    aanmaakverzoek: dict = {}
    geplaatst: dict = {}

    def log_message(self, *args) -> None:
        pass

    def do_POST(self) -> None:
        lengte = int(self.headers.get("Content-Length", "0"))
        inhoud = self.rfile.read(lengte) if lengte else b""
        type(self).aanmaakverzoek = {
            "auth": self.headers.get("Authorization", ""),
            "body": json.loads(inhoud.decode("utf-8")),
            "uploadlengte": self.headers.get("X-Upload-Content-Length", ""),
            "pad": self.path,
        }
        adres = f"http://127.0.0.1:{self.server.server_address[1]}/upload/sessie"
        self.send_response(200)
        self.send_header("Location", adres)
        self.send_header("Content-Length", "0")
        self.end_headers()

    def do_PUT(self) -> None:
        lengte = int(self.headers.get("Content-Length", "0"))
        inhoud = self.rfile.read(lengte) if lengte else b""
        type(self).geplaatst = {"body": inhoud,
                                "contenttype": self.headers.get("Content-Type", "")}
        antwoord = json.dumps({"id": "abc123", "status": "uploaded"}).encode("utf-8")
        self.send_response(201)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(antwoord)))
        self.end_headers()
        self.wfile.write(antwoord)


class YouTubeTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        _YouTubeHandler.aanmaakverzoek = {}
        _YouTubeHandler.geplaatst = {}
        cls.server = ThreadingHTTPServer(("127.0.0.1", 0), _YouTubeHandler)
        cls.thread = threading.Thread(target=cls.server.serve_forever, daemon=True)
        cls.thread.start()
        cls.eindpunt = (f"http://127.0.0.1:{cls.server.server_address[1]}"
                        "/upload/youtube/v3/videos")

    @classmethod
    def tearDownClass(cls) -> None:
        cls.server.shutdown()
        cls.server.server_close()

    def test_youtube_stuurt_de_bytes_naar_het_locatieadres(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            bestand = Path(tmp) / "clip.mp4"
            inhoud = b"video" * 700
            bestand.write_bytes(inhoud)

            uit = overdracht.upload_naar_youtube(bestand, sleutel="YOUTUBETOKEN", titel="Testclip",
                                                 eindpunt=self.eindpunt)

            self.assertEqual(uit["status"], 201)
            self.assertEqual(uit["video_id"], "abc123")
            self.assertEqual(uit["grootte"], len(inhoud))
            self.assertEqual(_YouTubeHandler.aanmaakverzoek["auth"], "Bearer YOUTUBETOKEN")
            self.assertEqual(_YouTubeHandler.aanmaakverzoek["body"]["snippet"]["title"], "Testclip")
            self.assertIn("uploadType=resumable", _YouTubeHandler.aanmaakverzoek["pad"])
            self.assertEqual(_YouTubeHandler.aanmaakverzoek["uploadlengte"], str(len(inhoud)))
            self.assertEqual(_YouTubeHandler.geplaatst["body"], inhoud)
            self.assertEqual(_YouTubeHandler.geplaatst["contenttype"], "application/octet-stream")

    def test_youtube_zonder_sleutel_stopt_met_uitleg(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            bestand = Path(tmp) / "a.mp4"
            bestand.write_bytes(b"x")
            with self.assertRaises(overdracht.DienstFout) as fout:
                overdracht.upload_naar_youtube(bestand, sleutel="", eindpunt=self.eindpunt)
            self.assertIn("YOUTUBE_ACCESS_TOKEN", str(fout.exception))


class _WeigerHandler(BaseHTTPRequestHandler):
    """Een dienst die elk verzoek met een foutcode afwijst, met tekst erbij."""

    def log_message(self, *args) -> None:
        pass

    def do_POST(self) -> None:
        lengte = int(self.headers.get("Content-Length", "0"))
        if lengte:
            self.rfile.read(lengte)
        tekst = b'{"error": "invalid_token"}'
        self.send_response(401)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(tekst)))
        self.end_headers()
        self.wfile.write(tekst)


class FoutmeldingTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.server = ThreadingHTTPServer(("127.0.0.1", 0), _WeigerHandler)
        cls.thread = threading.Thread(target=cls.server.serve_forever, daemon=True)
        cls.thread.start()
        cls.eindpunt = f"http://127.0.0.1:{cls.server.server_address[1]}"

    @classmethod
    def tearDownClass(cls) -> None:
        cls.server.shutdown()
        cls.server.server_close()

    def test_een_weigering_noemt_de_code_en_de_tekst_van_de_dienst(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            bestand = Path(tmp) / "a.mov"
            bestand.write_bytes(b"x")
            with self.assertRaises(overdracht.DienstFout) as fout:
                overdracht.upload_naar_vimeo(bestand, sleutel="SLECHT", eindpunt=self.eindpunt)
            bericht = str(fout.exception)
            self.assertIn("401", bericht)
            self.assertIn("invalid_token", bericht)


class TabelTest(unittest.TestCase):
    def test_opties_bevat_de_drie_nummers(self) -> None:
        self.assertEqual([nummer for nummer, _, _ in overdracht.OPTIES], [59, 74, 75])

    def test_beschrijf_toont_de_titels_en_functies(self) -> None:
        tekst = overdracht.beschrijf()
        for nummer, titel, functie in overdracht.OPTIES:
            self.assertIn(str(nummer), tekst)
            self.assertIn(titel, tekst)
            self.assertIn(functie, tekst)


if __name__ == "__main__":
    unittest.main()
