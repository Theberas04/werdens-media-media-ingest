"""Tests voor groep ET (3000-boek 2941-2960): diagnose en support.

Elke functie wordt getoetst met echte tijdelijke bestanden (``tempfile``) en met
vervangende lezers en verbinders, zodat de regels zelf getoetst worden zonder de
schijven of het netwerk van de computer aan te raken. Waar een functie niets kan
bepalen of een handeling niet zelf kan uitvoeren, hoort de uitkomst dat met een
reden te melden in plaats van te doen alsof — dat wordt per functie nagegaan.

De proefgegevens worden altijd met ``json.dumps`` geschreven, nooit met een
f-string waarin een pad staat: op Windows zijn backslashes in JSON een
stuurteken en dan leest de functie niets.
"""
from __future__ import annotations

import json
import tempfile
import unittest
from pathlib import Path

from applicatie import diagnose


def schijf_lezer_met(**waarden):
    """Een vervangende schijflezer met vaste, gezonde cijfers."""
    def lezer(_pad=None, **_extra):
        stand = {"bekend": True, "gezondheid": "Healthy", "temperatuur_c": 35.0,
                 "slijtage_procent": 5.0, "draaiuren": 1000.0, "leesfouten": 0.0,
                 "schrijffouten": 0.0, "model": "TestSSD", "pad": str(_pad)}
        stand.update(waarden)
        return stand

    return lezer


def netwerk_lezer_met(uitkomst="in orde"):
    """Een vervangende netwerkcontrole met één kaart in de opgegeven toestand."""
    def lezer():
        return {"controles": [{"naam": "Netwerkkaart eth0", "uitkomst": uitkomst,
                               "detail": "10 Gbit/s"}],
                "kaarten": [], "hostnaam": "test", "adres": "10.0.0.1"}

    return lezer


def vaste_meting(schrijven=500.0, lezen=520.0, bytes_=1024):
    """Een vervangende snelheidsmeting met vaste waarden."""
    def meting(_map, **_extra):
        return {"map": str(_map), "bytes": bytes_, "schrijven_mbps": schrijven,
                "lezen_mbps": lezen, "controlesom": "abc", "opgeruimd": True}

    return meting


class Melder:
    """Een proefmelder die bijhoudt wat er verstuurd is."""

    def __init__(self, verstuurd=True, fout=None):
        self.verstuurd = verstuurd
        self.fout = fout
        self.berichten: list[tuple[str, str]] = []

    def stuur(self, onderwerp, bericht):
        self.berichten.append((onderwerp, bericht))
        if self.fout is not None:
            raise self.fout
        return {"verstuurd": self.verstuurd,
                "kanaal": "webhook",
                "fout": "" if self.verstuurd else "geen kanaal ingesteld"}


class Basis(unittest.TestCase):
    def test_optietabel_dekt_2941_tot_2960(self):
        nummers = [n for n, _t, _f in diagnose.OPTIES]
        self.assertEqual(nummers, list(range(2941, 2961)))
        self.assertEqual(len(diagnose.OPTIES), 20)

    def test_elke_optie_heeft_een_bestaande_functie(self):
        for rij in diagnose.tabel():
            self.assertTrue(rij["beschikbaar"], rij["functienaam"])

    def test_nog_na_te_gaan_heeft_altijd_een_reden(self):
        self.assertTrue(diagnose.NOG_NA_TE_GAAN)
        for punt in diagnose.NOG_NA_TE_GAAN:
            self.assertTrue(punt["onderwerp"])
            self.assertTrue(punt["waarom"])

    def test_foutcodes_hebben_uitleg_en_oplossing(self):
        self.assertTrue(diagnose.FOUTCODES)
        for code, gegeven in diagnose.FOUTCODES.items():
            self.assertTrue(code)
            self.assertTrue(gegeven.get("uitleg"), code)
            self.assertTrue(gegeven.get("oplossing"), code)
            self.assertTrue(gegeven.get("bron"), code)

    def test_vindbaar_in_applicatie(self):
        import applicatie
        self.assertTrue(hasattr(applicatie, "diagnose"))


class DiagnosepakketTests(unittest.TestCase):
    def test_2941_stelt_pakket_samen_en_laat_geheimen_weg(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            log = root / "ingest.jsonl"
            log.write_text(json.dumps({"gebeurtenis": "start"}) + "\n", encoding="utf-8")
            status = root / "kofferstatus.json"
            status.write_text(json.dumps({"machine": "set-01", "activiteit": "rust"}),
                              encoding="utf-8")
            uit = diagnose.diagnosepakket_maken(
                root / "pakket", logboek_paden=[log], status_pad=status,
                instellingen={"remote_folder": "Ingest", "notify_smtp_password": "geheim"},
                machine="set-01", versie="3.0")
            self.assertEqual(uit["nummer"], 2941)
            self.assertEqual(uit["status"], "samengesteld")
            self.assertIn("notify_smtp_password", uit["weggelaten_sleutels"])
            pakketmap = Path(uit["pakketmap"])
            self.assertTrue((pakketmap / "manifest.json").is_file())
            self.assertTrue((pakketmap / "instellingen.json").is_file())
            self.assertTrue(Path(uit["zip"]).is_file())
            inhoud = json.loads((pakketmap / "instellingen.json").read_text(encoding="utf-8"))
            self.assertNotIn("notify_smtp_password", inhoud)

    def test_2941_meldt_ontbrekend_logboek(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            uit = diagnose.diagnosepakket_maken(root / "pakket",
                                                logboek_paden=[root / "weg.jsonl"])
            self.assertTrue(uit["reden"])
            self.assertIn(str(root / "weg.jsonl"), uit["reden"])


class LogboekDownloadTests(unittest.TestCase):
    def test_2942_kopieert_logboeken(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            log = root / "audittrail.jsonl"
            log.write_text(json.dumps({"regel": 1}) + "\n", encoding="utf-8")
            uit = diagnose.logboeken_downloaden([log], uitvoermap=root / "download")
            self.assertEqual(uit["status"], "gedownload")
            self.assertEqual(uit["logboeken"][0]["bytes"], log.stat().st_size)
            self.assertTrue(Path(uit["logboeken"][0]["pad"]).is_file())

    def test_2942_zonder_logboeken_geen_uitkomst(self):
        uit = diagnose.logboeken_downloaden([], uitvoermap="/ergens")
        self.assertEqual(uit["status"], "geen_logboeken")
        self.assertTrue(uit["reden"])


class FoutcodeTests(unittest.TestCase):
    def test_2943_gevonden_code_geeft_uitleg(self):
        uit = diagnose.foutcode_opzoeken("in-002")
        self.assertEqual(uit["status"], "gevonden")
        self.assertEqual(uit["code"], "IN-002")
        self.assertTrue(uit["uitleg"])
        self.assertTrue(uit["oplossing"])

    def test_2943_onbekende_code_meldt_reden(self):
        uit = diagnose.foutcode_opzoeken("XX-999")
        self.assertEqual(uit["status"], "onbekend")
        self.assertTrue(uit["reden"])

    def test_2943_zonder_code_niet_vast_te_stellen(self):
        uit = diagnose.foutcode_opzoeken("  ")
        self.assertEqual(uit["status"], "onbekend")


class HulpOpAfstandTests(unittest.TestCase):
    def test_2944_zonder_toestemming_geweigerd(self):
        uit = diagnose.externe_hulp_op_afstand(bevestigd=False)
        self.assertEqual(uit["status"], "geweigerd")
        self.assertIsNone(uit["sessie"])

    def test_2944_met_toestemming_samengesteld(self):
        uit = diagnose.externe_hulp_op_afstand(bevestigd=True, adres="support.example",
                                               duur_minuten=15, machine="set-01")
        self.assertEqual(uit["status"], "samengesteld")
        self.assertEqual(uit["sessie"]["duur_minuten"], 15)
        self.assertIn("support.example", uit["sessie"]["adres"])

    def test_2945_zonder_toestemming_geweigerd(self):
        uit = diagnose.scherm_delen_met_support(bevestigd=False)
        self.assertEqual(uit["status"], "geweigerd")

    def test_2945_met_toestemming_deelt_opgegeven_schermen(self):
        uit = diagnose.scherm_delen_met_support(bevestigd=True, schermen=["preview", "logboek"])
        self.assertEqual(uit["status"], "samengesteld")
        self.assertEqual(uit["sessie"]["schermen"], ["preview", "logboek"])

    def test_2960_zonder_toestemming_geweigerd(self):
        uit = diagnose.op_afstand_meekijken(bevestigd=False)
        self.assertEqual(uit["status"], "geweigerd")

    def test_2960_met_toestemming_alleen_lezen(self):
        with tempfile.TemporaryDirectory() as tmp:
            log = Path(tmp) / "audittrail.jsonl"
            log.write_text(json.dumps({"regel": 1}) + "\n", encoding="utf-8")
            uit = diagnose.op_afstand_meekijken(bevestigd=True, logboek_paden=[log],
                                                machine="set-01")
            self.assertEqual(uit["status"], "samengesteld")
            self.assertTrue(uit["sessie"]["alleen_lezen"])
            self.assertEqual(uit["sessie"]["logboeken"], [log.as_posix()])


class MeldingTests(unittest.TestCase):
    def test_2946_zonder_melder_alleen_opgesteld(self):
        uit = diagnose.automatische_foutmelding({"code": "IN-002", "boodschap": "schijf vol"},
                                                machine="set-01")
        self.assertEqual(uit["status"], "melding_klaar")
        self.assertTrue(uit["reden"])
        self.assertIsNone(uit["verzonden"])

    def test_2946_met_melder_verzonden(self):
        melder = Melder()
        uit = diagnose.automatische_foutmelding("kaart onleesbaar", melder=melder)
        self.assertEqual(uit["status"], "verzonden")
        self.assertTrue(uit["verzonden"])
        self.assertEqual(len(melder.berichten), 1)

    def test_2946_melderfout_laat_inname_niet_vallen(self):
        melder = Melder(fout=RuntimeError("kanaal stuk"))
        uit = diagnose.automatische_foutmelding("fout", melder=melder)
        self.assertEqual(uit["status"], "melding_klaar")
        self.assertTrue(uit["reden"])

    def test_2947_schrijft_crashrapport(self):
        with tempfile.TemporaryDirectory() as tmp:
            uit = diagnose.crashrapport_versturen(
                tmp, fout={"soort": "ValueError", "boodschap": "kapot", "spoor": "regel 3"},
                machine="set-01", versie="3.0")
            self.assertEqual(uit["status"], "vastgelegd")
            rapport = Path(uit["rapport_pad"])
            self.assertTrue(rapport.is_file())
            inhoud = json.loads(rapport.read_text(encoding="utf-8"))
            self.assertEqual(inhoud["soort"], "ValueError")

    def test_2947_zonder_foutgegevens_meldt_reden(self):
        with tempfile.TemporaryDirectory() as tmp:
            uit = diagnose.crashrapport_versturen(tmp)
            self.assertEqual(uit["status"], "vastgelegd")
            self.assertTrue(uit["reden"])

    def test_2956_stelt_samenvatting_op(self):
        uit = diagnose.technische_samenvatting_sturen(
            {"code": "NET-001", "boodschap": "server onbereikbaar"},
            context={"kaart": "A001", "fase": "upload"}, machine="set-01")
        self.assertEqual(uit["status"], "opgesteld")
        self.assertIn("A001", uit["samenvatting"])
        self.assertIn("server onbereikbaar", uit["samenvatting"])

    def test_2956_met_melder_verzonden(self):
        melder = Melder()
        uit = diagnose.technische_samenvatting_sturen("fout", melder=melder)
        self.assertEqual(uit["status"], "opgesteld")
        self.assertTrue(uit["verzonden"])


class ZelfDiagnoseTests(unittest.TestCase):
    def test_2948_alles_in_orde(self):
        with tempfile.TemporaryDirectory() as tmp:
            uit = diagnose.zelfdiagnose_bij_opstarten(
                schijf_paden=["/mnt/a"], rechten_paden=[tmp],
                schijf_lezer=schijf_lezer_met(), netwerk_lezer=netwerk_lezer_met())
            self.assertEqual(uit["status"], "goed")
            self.assertEqual(uit["problemen"], [])

    def test_2948_zwakke_schijf_waarschuwt(self):
        uit = diagnose.zelfdiagnose_bij_opstarten(
            schijf_paden=["/mnt/a"], schijf_lezer=schijf_lezer_met(slijtage_procent=97.0),
            netwerk=False)
        self.assertEqual(uit["status"], "waarschuwing")
        self.assertTrue(uit["problemen"])

    def test_2948_niets_om_te_controleren(self):
        uit = diagnose.zelfdiagnose_bij_opstarten(netwerk=False)
        self.assertEqual(uit["status"], "niet_vast_te_stellen")
        self.assertTrue(uit["reden"])


class NetwerkDiagnoseTests(unittest.TestCase):
    def _verbinder(self, bereikbaar):
        def verbinder(host, poort, timeout):
            return (True, "") if host in bereikbaar else (False, "geen antwoord")
        return verbinder

    def test_2949_alle_doelen_bereikbaar(self):
        uit = diagnose.netwerkdiagnose_uitvoeren(
            ["server.lokaal", "cloud.example:443"],
            verbinder=self._verbinder({"server.lokaal", "cloud.example"}))
        self.assertEqual(uit["status"], "goed")
        self.assertEqual(uit["onbereikbaar"], [])

    def test_2949_onbereikbaar_doel_waarschuwt(self):
        uit = diagnose.netwerkdiagnose_uitvoeren(
            ["server.lokaal", "cloud.example:443"],
            verbinder=self._verbinder({"server.lokaal"}))
        self.assertEqual(uit["status"], "waarschuwing")
        self.assertIn("cloud.example:443", uit["onbereikbaar"])

    def test_2949_zonder_doelen_niet_vast_te_stellen(self):
        uit = diagnose.netwerkdiagnose_uitvoeren([])
        self.assertEqual(uit["status"], "niet_vast_te_stellen")


class SchijfEnPrestatieTests(unittest.TestCase):
    def test_2950_gezonde_schijf_goed(self):
        uit = diagnose.schijfdiagnose_starten(["/mnt/a"], lezer=schijf_lezer_met())
        self.assertEqual(uit["status"], "goed")
        self.assertEqual(uit["zwak"], [])

    def test_2950_versleten_schijf_waarschuwt(self):
        uit = diagnose.schijfdiagnose_starten(["/mnt/a"],
                                              lezer=schijf_lezer_met(slijtage_procent=97.0))
        self.assertEqual(uit["status"], "waarschuwing")
        self.assertIn("/mnt/a", uit["zwak"])

    def test_2950_zonder_schijven_niet_vast_te_stellen(self):
        uit = diagnose.schijfdiagnose_starten([])
        self.assertEqual(uit["status"], "niet_vast_te_stellen")

    def test_2951_meet_prestatie(self):
        with tempfile.TemporaryDirectory() as tmp:
            uit = diagnose.prestatieprofiel_meten(tmp, meting=vaste_meting(schrijven=480.0),
                                                  verwachte_mbps=400.0)
            self.assertEqual(uit["status"], "goed")
            self.assertEqual(uit["schrijven_mbps"], 480.0)

    def test_2951_onder_verwachting_waarschuwt(self):
        with tempfile.TemporaryDirectory() as tmp:
            uit = diagnose.prestatieprofiel_meten(tmp, meting=vaste_meting(schrijven=100.0),
                                                  verwachte_mbps=400.0)
            self.assertEqual(uit["status"], "waarschuwing")
            self.assertTrue(uit["traag"])

    def test_2951_ontbrekende_map_niet_vast_te_stellen(self):
        uit = diagnose.prestatieprofiel_meten("/bestaat/niet", meting=vaste_meting())
        self.assertEqual(uit["status"], "niet_vast_te_stellen")


class HerhaalEnModusTests(unittest.TestCase):
    def test_2952_reproduceert_fout(self):
        def kapot():
            raise ValueError("zelfde fout")

        stappen = [{"naam": "inlezen", "actie": lambda: "ok"},
                   {"naam": "verwerken", "actie": kapot},
                   {"naam": "wegschrijven", "actie": lambda: "ok"}]
        uit = diagnose.fout_reproduceren(stappen)
        self.assertEqual(uit["status"], "gereproduceerd")
        self.assertEqual(uit["gefaald_bij"], 2)

    def test_2952_zonder_fout(self):
        stappen = [{"naam": "stap", "actie": lambda: "ok"}]
        uit = diagnose.fout_reproduceren(stappen)
        self.assertEqual(uit["status"], "geen_fout")

    def test_2953_statuspagina_bundelt_alles(self):
        uit = diagnose.interne_statuspagina(
            status={"activiteit": "innemen", "kaart": "A001", "voortgang": {"percent": 40}},
            schijven=[{"naam": "ssd-a", "meetbaar": True, "vrij_procent": 55, "oordeel": "ruim"}],
            wachtrijen={"upload": 2}, laatste_fouten=["IN-002"],
            machine="set-01")
        self.assertEqual(uit["status"], "getoond")
        self.assertEqual(uit["overzicht"]["wachtrijen"], {"upload": 2})
        self.assertIn("ssd-a", uit["tekst"])

    def test_2954_aan_en_uit(self):
        with tempfile.TemporaryDirectory() as tmp:
            vlag = Path(tmp) / "onderhoud.json"
            aan = diagnose.onderhoudsmodus_inschakelen(vlag, actief=True, reden="reparatie")
            self.assertEqual(aan["status"], "ingeschakeld")
            self.assertTrue(diagnose.in_onderhoudsmodus(vlag)["actief"])
            uit = diagnose.onderhoudsmodus_inschakelen(vlag, actief=False)
            self.assertEqual(uit["status"], "uitgeschakeld")
            self.assertFalse(diagnose.in_onderhoudsmodus(vlag)["actief"])

    def test_2955_veilig_profiel_zet_uitbreidingen_uit(self):
        uit = diagnose.veilige_modus_starten(instellingen={"meldingen": True,
                                                           "cloud_synchronisatie": False})
        self.assertEqual(uit["status"], "veilig_profiel")
        self.assertIn("meldingen", uit["verdachte_uitbreidingen"])
        self.assertTrue(all(not u["stond_aan"] or u["naam"] in uit["verdachte_uitbreidingen"]
                            for u in uit["uitbreidingen_uit"]))


class TicketEnFoutTests(unittest.TestCase):
    def test_2957_maakt_ticket_met_nummer(self):
        with tempfile.TemporaryDirectory() as tmp:
            ticket_pad = Path(tmp) / "tickets.jsonl"
            pakket = Path(tmp) / "diagnosepakket"
            pakket.mkdir()
            eerste = diagnose.supportticket_aanmaken("inname valt stil",
                                                     ticket_pad=ticket_pad,
                                                     diagnosepakket_pad=pakket,
                                                     machine="set-01")
            self.assertEqual(eerste["status"], "aangemaakt")
            self.assertEqual(eerste["ticket_nummer"], 1)
            tweede = diagnose.supportticket_aanmaken("tweede melding", ticket_pad=ticket_pad)
            self.assertEqual(tweede["ticket_nummer"], 2)
            regels = [json.loads(r) for r in ticket_pad.read_text(encoding="utf-8").splitlines()]
            self.assertEqual(regels[0]["diagnosepakket"], pakket.as_posix())

    def test_2957_weigert_zonder_omschrijving(self):
        with tempfile.TemporaryDirectory() as tmp:
            ticket_pad = Path(tmp) / "tickets.jsonl"
            uit = diagnose.supportticket_aanmaken("   ", ticket_pad=ticket_pad)
            self.assertEqual(uit["status"], "geweigerd")
            self.assertFalse(ticket_pad.exists())

    def test_2958_herkent_eerder_gemelde_fout(self):
        geschiedenis = [{"nummer": 1, "moment": "2026-01-01T10:00:00+00:00",
                         "omschrijving": "IN-002: schijf vol",
                         "oplossing": "ruimte vrijmaken"}]
        uit = diagnose.terugkerende_fout_herkennen({"code": "IN-002"},
                                                   geschiedenis=geschiedenis)
        self.assertEqual(uit["status"], "eerder_gemeld")
        self.assertEqual(uit["treffers"][0]["nummer"], 1)
        self.assertTrue(uit["oplossing_geldt"])

    def test_2958_nieuwe_fout(self):
        uit = diagnose.terugkerende_fout_herkennen("nooit eerder gezien",
                                                   geschiedenis=[{"omschrijving": "iets anders"}])
        self.assertEqual(uit["status"], "nieuw")

    def test_2958_leest_eerdere_meldingen_uit_ticketbestand(self):
        with tempfile.TemporaryDirectory() as tmp:
            ticket_pad = Path(tmp) / "tickets.jsonl"
            ticket_pad.write_text(
                json.dumps({"nummer": 1, "omschrijving": "NET-001 server weg"}) + "\n",
                encoding="utf-8")
            uit = diagnose.terugkerende_fout_herkennen({"code": "NET-001"},
                                                       ticket_pad=ticket_pad)
            self.assertEqual(uit["status"], "eerder_gemeld")


class VerbindingTests(unittest.TestCase):
    def test_2959_pad_bereikbaar_en_onbereikbaar(self):
        with tempfile.TemporaryDirectory() as tmp:
            uit = diagnose.verbinding_testen_met_de_server(
                [{"naam": "leveringsmap", "adres": tmp, "soort": "pad"},
                 {"naam": "weg", "adres": str(Path(tmp) / "niet"), "soort": "pad"}])
            self.assertEqual(uit["status"], "waarschuwing")
            self.assertIn("weg", uit["onbereikbaar"])
            self.assertEqual(uit["resultaten"][0]["bereikbaar"], True)

    def test_2959_url_met_opener(self):
        class Antwoord:
            status = 200

            def __enter__(self):
                return self

            def __exit__(self, *_):
                return False

        uit = diagnose.verbinding_testen_met_de_server(
            [{"naam": "server", "adres": "https://server.example/health", "soort": "url"}],
            opener=lambda url, timeout: Antwoord())
        self.assertEqual(uit["status"], "goed")

    def test_2959_zonder_doelen_niet_vast_te_stellen(self):
        uit = diagnose.verbinding_testen_met_de_server([])
        self.assertEqual(uit["status"], "niet_vast_te_stellen")


if __name__ == "__main__":
    unittest.main()
