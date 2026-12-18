"""Start de Werdens Media Media Ingest-applicatie.

Volgorde: eerste installatie of aanmelden, dan het dashboard met alleen de
schermen die bij de rol van de gebruiker horen.
"""
from __future__ import annotations

import hashlib
import json
import shutil
import sys
import tempfile
import threading
import time
import traceback
from datetime import datetime, timedelta, timezone
from pathlib import Path

import tkinter as tk

from applicatie.accounts import AccountsStore, app_data_dir, werkruimte_tabel
from applicatie.app_settings import SETTINGS_NAME, SettingsStore
from applicatie.dashboard_ui import APP_VERSION, asset_path, MediaIngestDashboard
from applicatie.koffermeldpunt import Meldpunt
from applicatie.kofferstatus import schrijf_status, statushaam
from applicatie.login_ui import LoginWindow
from applicatie.notifications import Melder
from doorgifte.onedrive import UploadQueue
from werdens_media_ingest import IngestCancelled, ingest_card, ruimte_prognose_opdracht, verify_manifest

DEMO_FILES = {
    "PRIVATE/CLIPS/A001_C001_0601AB.mov": b"synthetic demo clip one" * 64,
    "PRIVATE/CLIPS/A001_C002_0601AB.mov": b"synthetic demo clip two" * 48,
    "PRIVATE/SOUND/A001_0001.wav": b"synthetic demo audio" * 24,
    "sidecar.xml": b"<clip><checksum>synthetic</checksum></clip>",
}
QUEUE_NAME = "uploadqueue.json"
ACCOUNTS_NAME = "accounts.json"


def build_demo(base: Path, naam: str = "CARD-A") -> dict:
    """Maak wegwerpbare synthetische kaartmedia; geen camera- of klantgegevens."""
    card = base / naam
    ssd_a, ssd_b = base / "SSD-A", base / "SSD-B"
    for folder in (card, ssd_a, ssd_b):
        folder.mkdir(parents=True, exist_ok=True)
    for relative, payload in DEMO_FILES.items():
        target = card / relative
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_bytes(payload)
    return {"card": card, "ssd_a": ssd_a, "ssd_b": ssd_b}


def _demo_paths() -> Path:
    return Path(tempfile.gettempdir()) / "wm-dashboard-demo"


def laad_logo(root: tk.Misc, breedte: int = 48):
    pad = asset_path("werdens-media-logo.png")
    if not pad.is_file():
        return None
    try:
        image = tk.PhotoImage(file=str(pad))
        deler = max(1, (image.width() + breedte - 1) // breedte)
        return image.subsample(deler, deler)
    except tk.TclError:
        return None


class App:
    """Regelt aanmelden, het dashboard en afmelden binnen één venster."""

    def __init__(self, root: tk.Misc, *, accounts_path=None, settings_path=None, queue_path=None,
                 test_mode: bool = False):
        self.root = root
        self.test_mode = test_mode
        data = app_data_dir()
        self.accounts_path = Path(accounts_path) if accounts_path else data / ACCOUNTS_NAME
        self.settings_path = Path(settings_path) if settings_path else data / SETTINGS_NAME
        self.queue_path = Path(queue_path) if queue_path else data / QUEUE_NAME
        self.store = AccountsStore.load(self.accounts_path)
        self.settings = SettingsStore.load(self.settings_path)
        self.queue = UploadQueue.load(self.queue_path)
        self.logo = laad_logo(root)
        self.dashboard = None

    def start(self):
        """Toont het aanmeldscherm, of de eerste installatie als er nog geen beheerder is."""
        self._clear()
        LoginWindow(self.root, self.store, self.toon_dashboard, logo=self.logo,
                    melder=Melder(self.settings))

    def _clear(self):
        self.dashboard = None
        for kind in self.root.winfo_children():
            kind.destroy()

    def toon_dashboard(self, gebruiker: dict):
        self._clear()
        self.dashboard = MediaIngestDashboard(
            self.root, session=gebruiker, store=self.store, settings=self.settings,
            upload_queue=self.queue, test_mode=self.test_mode, on_logout=self.afmelden,
        )

    def afmelden(self):
        self.queue.save()
        self.store.save()
        self.start()


def run_selftest(report_path: str | Path) -> int:
    report_file = Path(report_path)
    report = {"version": APP_VERSION, "app_loaded": False}
    data = Path(tempfile.mkdtemp(prefix="wm-selftest-data-"))
    root = None
    try:
        root = tk.Tk()
        root.withdraw()
        app = App(root, accounts_path=data / ACCOUNTS_NAME, settings_path=data / SETTINGS_NAME,
                  queue_path=data / QUEUE_NAME, test_mode=True)
        admin = app.store.setup_admin("Test Beheerder", "Beheer-Wachtwoord-1")
        operator = app.store.create_user("Test Operator", "operator", "Operator-Wachtwoord-1", actor=admin)
        app.store.create_user("Test Kijker", "kijker", "Kijker-Wachtwoord-1", actor=admin)
        onedrive = data / "onedrive"
        onedrive.mkdir()
        app.settings.set("onedrive_root", str(onedrive))
        report["app_loaded"] = True

        app.start()
        report["login_screen"] = True

        app.toon_dashboard(app.store.authenticate(admin["id"], "Beheer-Wachtwoord-1"))
        dashboard = app.dashboard
        report["admin_views"] = [view for view, _ in dashboard.views]
        report["admin_navigation_buttons"] = len(dashboard.nav_buttons)

        # Elk scherm van de beheerder wordt echt opgebouwd. Zonder deze ronde valt een scherm dat
        # niet meer opent pas op in de schermafdrukstap, en die mag niet het uitbrengen stoppen.
        app.root.update_idletasks()
        report["views_rendered"] = []
        for view_id in [view for view, _ in dashboard.views]:
            dashboard.show_view(view_id)
            app.root.update_idletasks()
            report["views_rendered"].append(view_id)

        app.toon_dashboard(app.store.authenticate(operator["id"], "Operator-Wachtwoord-1"))
        report["operator_views"] = [view for view, _ in app.dashboard.views]

        # Elke rol zonder beheerdersrechten krijgt precies de schermen die erbij horen.
        app.store.create_user("Test Controleur", "controleur", "Controle-Wachtwoord-1", actor=admin)
        app.store.create_user("Test Kijker2", "kijker", "Kijker-Wachtwoord-2", actor=admin)
        app.toon_dashboard(app.store.authenticate(
            next(u["id"] for u in app.store.selectable() if u["display_name"] == "Test Controleur"),
            "Controle-Wachtwoord-1"))
        report["controleur_views"] = [view for view, _ in app.dashboard.views]
        app.toon_dashboard(app.store.authenticate(
            next(u["id"] for u in app.store.selectable() if u["display_name"] == "Test Kijker2"),
            "Kijker-Wachtwoord-2"))
        report["kijker_views"] = [view for view, _ in app.dashboard.views]
        try:
            app.store.create_user("Stiekem", "kijker", "Wachtwoord-1",
                                  actor=app.store.authenticate(
                                      next(u["id"] for u in app.store.selectable()
                                           if u["display_name"] == "Test Controleur"),
                                      "Controle-Wachtwoord-1"))
        except PermissionError:
            report["geweigerd_gelogd"] = any(
                regel.get("result") == "geweigerd" for regel in app.store.audit_log())
        else:
            report["geweigerd_gelogd"] = False

        app.toon_dashboard(app.store.authenticate(admin["id"], "Beheer-Wachtwoord-1"))
        dashboard = app.dashboard
        dashboard.upload_after_var.set(True)
        demo = build_demo(data / "demo")

        # Een eigen werkruimte: de beheerder maakt hem, de operator gebruikt hem, en
        # een rol zonder het recht kan hem niet krijgen.
        ruimte = app.store.werkruimte_toevoegen(
            "Bruiloften", "ingest", bron=str(demo["card"]), bestemming=str(demo["ssd_a"]),
            rollen=["operator"], actor=admin)
        report["eigen_werkruimte"] = ruimte["naam"]
        report["werkruimtes_operator"] = [r["naam"] for r in app.store.werkruimtes_voor("operator")]
        report["werkruimte_voor_kijker"] = [r["naam"] for r in app.store.werkruimtes_voor("kijker")]
        try:
            app.store.werkruimte_toevoegen("Stiekem innemen", "ingest", rollen=["kijker"], actor=admin)
        except ValueError:
            report["eigen_ruimte_voor_kijker_geweigerd"] = True
        else:
            report["eigen_ruimte_voor_kijker_geweigerd"] = False
        report["pad_binnen_werkruimte"] = app.store.mag_pad(
            "operator", str(Path(demo["ssd_a"]) / "PRODUCTIE"))
        report["pad_buiten_werkruimte"] = not app.store.mag_pad("operator", "D:\\elders\\kaart")
        app.toon_dashboard(app.store.authenticate(operator["id"], "Operator-Wachtwoord-1"))
        report["operator_navigatie"] = [label for _soort, label in app.dashboard.views]
        app.toon_dashboard(app.store.authenticate(admin["id"], "Beheer-Wachtwoord-1"))
        dashboard = app.dashboard
        dashboard.show_view("users")
        box = getattr(dashboard, "ruimte_box", None)
        regels = box.get("1.0", "end").strip().splitlines() if box is not None else []
        report["werkruimtetabel_regels"] = len(regels)
        if len(regels) < 9:
            raise AssertionError("De werkruimtetabel op het scherm hoort gevuld te zijn")
        report["werkruimtelabel"] = dashboard.ruimte_pick.get()
        uitkomst = dashboard.run_job_sync(
            lambda: ingest_card(demo["card"], [demo["ssd_a"], demo["ssd_b"]],
                               "CAM-A-001", "Selftest draaidag"),
            job_type="ingest")[1]
        report["ingest_status"] = uitkomst["status"]
        manifest = Path(uitkomst["destinations"][0]) / "WERDENS_MEDIA_SHA256.json"
        report["verify_status"] = dashboard.run_job_sync(
            lambda: verify_manifest(manifest), job_type="verify")[1]["status"]

        # De ingest hoort zelf de upload te starten; daar wachten we op.
        deadline = time.time() + 60
        while dashboard.last_report is None and time.time() < deadline:
            dashboard.pump_jobs()
            time.sleep(0.05)
        rapport = dashboard.last_report or {}
        report["upload_uploaded"] = rapport.get("uploaded", 0)
        report["upload_verified"] = verify_manifest(
            onedrive / "Werdens Media Ingest" / "Selftest_draaidag" / "CAM-A-001"
            / "WERDENS_MEDIA_SHA256.json")["status"] if rapport.get("uploaded") else "geen upload"
        report["queue_jobs"] = len(dashboard.queue.jobs())
        report["audit_entries"] = len(app.store.audit_log())
        report["synthetic_sha256"] = hashlib.sha256(next(iter(DEMO_FILES.values()))).hexdigest()

        if report["ingest_status"] != "verified" or report["verify_status"] != "verified":
            raise AssertionError("Synthetische ingest of controle is niet geslaagd")
        if report["upload_uploaded"] != 1 or report["upload_verified"] != "verified":
            raise AssertionError("Synthetische upload is niet geslaagd")
        for scherm in ("users", "settings", "onedrive", "audit"):
            if scherm not in report["admin_views"]:
                raise AssertionError(f"Beheerder mist het scherm {scherm}")
        for scherm in ("users", "settings", "audit"):
            if scherm in report["operator_views"]:
                raise AssertionError(f"Operator ziet {scherm} terwijl dat niet mag")
        for scherm in ("ingest", "onedrive", "users", "settings", "audit"):
            if scherm in report["controleur_views"]:
                raise AssertionError(f"Controleur ziet {scherm} terwijl dat niet mag")
        for scherm in ("ingest", "verify", "onedrive", "users", "settings", "audit"):
            if scherm in report["kijker_views"]:
                raise AssertionError(f"Kijker ziet {scherm} terwijl dat niet mag")
        if not report.get("geweigerd_gelogd"):
            raise AssertionError("Een geweigerde beheerdersactie hoort in het logboek te staan")
        if report.get("eigen_werkruimte") not in report.get("operator_navigatie", []):
            raise AssertionError("De eigen werkruimte hoort in de navigatie van de operator te staan")
        if not report.get("eigen_ruimte_voor_kijker_geweigerd"):
            raise AssertionError("Een rol zonder recht mag geen eigen innameruimte krijgen")
        if not report.get("pad_binnen_werkruimte"):
            raise AssertionError("Een pad binnen de werkruimte hoort toegestaan te zijn")
        if not report.get("pad_buiten_werkruimte"):
            raise AssertionError("Een pad buiten de werkruimtes hoort geweigerd te worden")
        report["status"] = "passed"
        code = 0
    except Exception as exc:
        report["status"] = "failed"
        report["error"] = f"{type(exc).__name__}: {exc}"
        report["traceback"] = traceback.format_exc()
        code = 1
    finally:
        if root is not None:
            try:
                root.destroy()
            except tk.TclError:
                pass
        shutil.rmtree(data, ignore_errors=True)
        report_file.parent.mkdir(parents=True, exist_ok=True)
        report_file.write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
    return code


def run_screenshots(out_dir: str | Path) -> int:
    """Leg de echte vensters vast: per scherm, per rol en met echte uitkomsten."""
    from PIL import ImageGrab

    doel = Path(out_dir)
    doel.mkdir(parents=True, exist_ok=True)
    data = Path(tempfile.mkdtemp(prefix="wm-shots-data-"))
    demo_root = _demo_paths()
    if demo_root.exists():
        shutil.rmtree(demo_root)
    demo = build_demo(demo_root)
    onedrive = demo_root / "OneDrive"
    onedrive.mkdir(parents=True, exist_ok=True)

    root = tk.Tk()
    app = App(root, accounts_path=data / ACCOUNTS_NAME, settings_path=data / SETTINGS_NAME,
              queue_path=data / QUEUE_NAME, test_mode=True)
    admin = app.store.setup_admin("Tom Werdens", "Beheer-Wachtwoord-1")
    app.store.create_user("Sanne Camera", "operator", "Operator-Wachtwoord-1", actor=admin)
    app.store.create_user("Ruben Controle", "controleur", "Controle-Wachtwoord-1", actor=admin)
    app.store.create_user("Kim Kijker", "kijker", "Kijker-Wachtwoord-1", actor=admin)
    app.store.werkruimte_toevoegen(
        "Bruiloften", "ingest", bron=str(demo["card"]), bestemming=str(demo["ssd_a"]),
        rollen=["operator"], actor=admin)
    app.store.werkruimte_toevoegen(
        "Bruiloften nakijken", "verify", rollen=["operator", "controleur"], actor=admin)
    app.settings.update(onedrive_root=str(onedrive), remote_folder="Werdens Media Ingest",
                        auto_upload=True, max_attempts=3)
    root.deiconify()
    root.lift()
    root.attributes("-topmost", True)

    def _scroll_naar_onder() -> None:
        """Het hele scherm naar beneden schuiven; de schuifregio wordt eerst opnieuw gemeten."""
        if app.dashboard is None:
            return
        canvas = app.dashboard.canvas
        canvas.update_idletasks()
        canvas.configure(scrollregion=canvas.bbox("all"))
        canvas.yview_moveto(1.0)
        canvas.update_idletasks()

    gemaakt: list[str] = []

    def capture(naam: str, scroll_bottom: bool = False, lees_verder: bool = False,
                scroll_fractie: float | None = None) -> str:
        if scroll_fractie is not None and app.dashboard is not None:
            canvas = app.dashboard.canvas
            canvas.update_idletasks()
            canvas.configure(scrollregion=canvas.bbox("all"))
            canvas.yview_moveto(scroll_fractie)
            canvas.update_idletasks()
        if scroll_bottom:
            _scroll_naar_onder()
        if lees_verder and app.dashboard is not None:
            box = getattr(app.dashboard, "ingest_result", None)
            tekstvak = getattr(box, "text_widget", None)
            if tekstvak is not None:
                tekstvak.see("end")
        for _ in range(6):
            root.update()
            root.update_idletasks()
        time.sleep(0.4)
        root.update()
        links, boven = root.winfo_rootx(), root.winfo_rooty()
        breedte, hoogte = root.winfo_width(), root.winfo_height()
        beeld = ImageGrab.grab(bbox=(links, boven, links + breedte, boven + hoogte))
        pad = doel / f"dashboard-{naam}.png"
        beeld.save(pad)
        print(f"SCREENSHOT {pad} {breedte}x{hoogte} {pad.stat().st_size} bytes", flush=True)
        gemaakt.append(naam)
        return str(pad)

    def capture_veld(naam: str, veld) -> str:
        """Leg een scherm vast met dit veld bovenaan in beeld.

        De fractie wordt berekend uit de echte plaats van het veld (eerst naar boven rollen, dan
        meten) in plaats van geraden: een scherm dat langer wordt mag de afbeelding niet langs het
        onderwerp laten schuiven.
        """
        fractie = None
        try:
            canvas = dashboard.canvas
            canvas.yview_moveto(0.0)
            canvas.update_idletasks()
            canvas.configure(scrollregion=canvas.bbox("all"))
            inhoud = canvas.bbox("all")
            hoogte = max(1, inhoud[3] - inhoud[1])
            y = veld.winfo_rooty() - canvas.winfo_rooty()
            fractie = max(0.0, min(1.0, (y - 10) / hoogte))
        except Exception as fout:  # noqa: BLE001 - een uitsnede mag de ronde niet laten vallen
            print(f"LET OP: uitsnede voor {naam} niet te berekenen: {fout}", flush=True)
        return capture(naam, scroll_fractie=fractie)

    app.start()
    root.update()
    capture("aanmelden")

    app.toon_dashboard(app.store.authenticate(admin["id"], "Beheer-Wachtwoord-1"))
    dashboard = app.dashboard
    dashboard.ingest_vars["source"].set(str(demo["card"]))
    dashboard.ingest_vars["ssd_a"].set(str(demo["ssd_a"]))
    dashboard.ingest_vars["ssd_b"].set(str(demo["ssd_b"]))
    dashboard.ingest_vars["card_id"].set("CAM-A-001")
    dashboard.ingest_vars["production"].set("Pilot draaidag 1")
    dashboard.confirm_var.set(True)
    dashboard.upload_after_var.set(True)
    dashboard.show_view("overview")
    capture("overzicht")
    dashboard.show_view("ingest")
    capture("ingest")

    dashboard.run_job_sync(
        lambda: ruimte_prognose_opdracht(demo["card"], [demo["ssd_a"], demo["ssd_b"]]),
        job_type="ruimte")
    capture("ruimteprognose", scroll_bottom=True, lees_verder=True)

    dashboard._start_ingest()
    deadline = time.time() + 90
    while (dashboard.busy or dashboard.jobs.qsize()) and time.time() < deadline:
        root.update()
        dashboard.pump_jobs()
        time.sleep(0.1)
    root.update()
    if dashboard.last_ingest is None:
        raise SystemExit("Screenshotmodus: de ingest leverde geen resultaat op — status: "
                         + dashboard.status_var.get()
                         + " — melding: " + dashboard.ingest_result_text.replace("\n", " | "))
    capture("resultaat", scroll_bottom=True)

    manifest = Path(dashboard.last_ingest["destinations"][1]) / "WERDENS_MEDIA_SHA256.json"
    dashboard.manifest_var.set(str(manifest))
    dashboard.show_view("verify")
    dashboard.run_job_sync(lambda: verify_manifest(manifest), job_type="verify")
    capture("controle")

    # Een echte mislukte upload: tweede kaart, waarvan het manifest verdwijnt.
    dashboard.upload_after_var.set(False)
    tweede = build_demo(demo_root, naam="CARD-B")
    dashboard.run_job_sync(
        lambda: ingest_card(tweede["card"], [tweede["ssd_a"], tweede["ssd_b"]],
                            "CAM-A-002", "Pilot draaidag 1"),
        job_type="ingest")
    kopie_b = tweede["ssd_a"] / "Pilot_draaidag_1" / "CAM-A-002"
    queue = dashboard._sync_queue()
    queue.add(kopie_b, card_id="CAM-A-002", shoot="Pilot draaidag 1")
    (kopie_b / "WERDENS_MEDIA_SHA256.json").unlink()
    queue.run_pending(online=True)
    deadline = time.time() + 15
    while (dashboard.busy or dashboard.jobs.qsize()) and time.time() < deadline:
        root.update()
        dashboard.pump_jobs()
        time.sleep(0.05)
    dashboard.show_view("onedrive")
    capture("onedrive")

    dashboard.show_view("users")
    capture("gebruikers")
    # Eerst het scherm opbouwen: de variabelen bestaan pas nadat dit scherm is getekend. Alles
    # hieronder is defensief, want een scherm dat tussen twee stappen is opgeruimd mag de hele
    # schermafdrukronde niet laten omvallen (dat gebeurde eerder met een bijwerkende widget).
    dashboard.show_view("settings")
    velden = getattr(dashboard, "instelling_vars", None)
    checks = getattr(dashboard, "instelling_checks", None)
    # Proefgegevens in de meldingsvelden, zodat de schermafdruk het kanaalwerk laat zien in plaats
    # van lege velden. Het wachtwoordveld blijft leeg: een voorbeeldwachtwoord in een schermafdruk
    # is een slecht idee.
    if velden is not None:
        for veld, waarde in (
            ("notify_method", "rss"),
            ("notify_rss_pad", str(doel / "meldingen.xml")),
            ("notify_smtp_server", "smtp.voorbeeld.nl"),
            ("notify_smtp_from", "innames@voorbeeld.nl"),
            ("notify_smtp_to", "productie@voorbeeld.nl"),
            ("notify_telegram_chat", "123456789"),
            ("notify_kanalen", '{"gereed": "geluid", "fout": "sms"}'),
        ):
            if veld in velden:
                velden[veld].set(waarde)
    if checks is not None and "notify_on_ready" in checks:
        checks["notify_on_ready"].set(True)
    capture("instellingen")
    capture_veld("instellingen-kanalen", getattr(dashboard, "kanalen_kader", None)
                 if getattr(dashboard, "kanalen_kader", None) is not None else dashboard.canvas)
    # De website van het studio-dashboard: een lokaal meldpunt zodat de knop 'Verbinding testen'
    # een echte uitkomst laat zien. De schermafdruk hoort te bewijzen dat de knop echt meldt en niet
    # alleen dat er een knop staat.
    proef_meldpunt = None
    try:
        proef_meldpunt = Meldpunt(Path(data) / "meldpunt-proef", poort=0, host="127.0.0.1").start()
        proefvelden = getattr(dashboard, "instelling_vars", None)
        if proefvelden is not None and "koffer_meld_adres" in proefvelden:
            proefvelden["koffer_meld_adres"].set(f"127.0.0.1:{proef_meldpunt.poort}")
        dashboard._test_koffer_verbinding()
        capture_veld("instellingen-flightcase",
                     getattr(dashboard, "koffer_verbinding_label", None) or dashboard.canvas)
    except Exception as fout:  # noqa: BLE001 - een uitsnede mag de ronde niet laten vallen
        print(f"LET OP: verbindingstest voor de schermafdruk niet gelukt: {fout}", flush=True)
    finally:
        if proef_meldpunt is not None:
            proef_meldpunt.stop()
    dashboard.show_view("audit")
    capture("logboek")

    # De flightcase in de studio. Het meldpunt wordt aangezet en er worden twee standen klaargezet,
    # zodat dit scherm laat zien wat het hoort te laten zien: een koffer met een vers bericht en een
    # koffer waarvan het bericht oud is. Zonder dat is de afbeelding een leeg scherm en daar leer je
    # niets van. De poort wordt door het systeem gekozen (0), zodat een bezette 8090 de ronde niet
    # laat omvallen.
    dashboard.show_view("koffer")
    try:
        bewaarmap = dashboard._meldpunt_pad()
        nu = datetime.now(timezone.utc).replace(microsecond=0)
        for naam, ouder, activiteit in (("SET-02", 25, "innemen"), ("SET-03", 4200, "rust")):
            moment = (nu - timedelta(seconds=ouder)).isoformat()
            schrijf_status(bewaarmap / statushaam(naam), {
                "machine": naam, "versie": APP_VERSION, "activiteit": activiteit,
                "kaart": "A001", "productie": "Pilot draaidag 1",
                "voortgang": {"percent": 42, "mbps": 610}, "temperatuur": 51,
                "tijd": moment, "ontvangen": moment,
                "schijven": [{"naam": "SSD-A", "meetbaar": True, "vrij_procent": 62,
                              "oordeel": "ruim"}],
                "waarschuwingen": [],
            })
        dashboard._meldpunt_dienst = Meldpunt(bewaarmap, poort=0, host="127.0.0.1").start()
        print(f"MELDPUNT {dashboard._meldpunt_dienst.poort} voor de schermafdruk", flush=True)
    except OSError as fout:
        print(f"LET OP: meldpunt voor de schermafdruk niet gestart: {fout}", flush=True)
    dashboard.show_view("koffer")
    capture("koffer")
    dashboard.show_view("documents")
    capture("documenten")

    app.toon_dashboard(app.store.authenticate(
        next(u["id"] for u in app.store.selectable() if u["display_name"] == "Sanne Camera"),
        "Operator-Wachtwoord-1"))
    app.dashboard.show_view("overview")
    capture("rol-operator")

    # Een eigen werkruimte van de operator: het scherm opent met de mappen erin.
    app.dashboard._open_werkruimte(next(ruimte for ruimte in app.store.werkruimtes()
                                        if ruimte["naam"] == "Bruiloften"))
    capture("werkruimte-eigen-ingest")

    # Een account zonder beheerdersrechten mag geen gebruikers aanmaken; die poging
    # hoort in het logboek te staan en is hier zichtbaar te maken.
    operator_actor = app.store.authenticate(
        next(u["id"] for u in app.store.selectable() if u["display_name"] == "Sanne Camera"),
        "Operator-Wachtwoord-1")
    try:
        app.store.create_user("Stiekem", "kijker", "Wachtwoord-1", actor=operator_actor)
    except PermissionError as fout:
        print(f"WEIGERING {fout}", flush=True)

    app.toon_dashboard(app.store.authenticate(
        next(u["id"] for u in app.store.selectable() if u["display_name"] == "Ruben Controle"),
        "Controle-Wachtwoord-1"))
    app.dashboard.show_view("overview")
    capture("rol-controleur")
    app.dashboard.show_view("verify")
    capture("rol-controleur-controle")

    app.toon_dashboard(app.store.authenticate(
        next(u["id"] for u in app.store.selectable() if u["display_name"] == "Kim Kijker"),
        "Kijker-Wachtwoord-1"))
    app.dashboard.show_view("overview")
    capture("rol-kijker")

    app.toon_dashboard(app.store.authenticate(admin["id"], "Beheer-Wachtwoord-1"))
    app.dashboard.show_view("audit")
    capture("logboek-geweigerd", scroll_bottom=True)

    # Het beheer van de werkruimtes zelf: tabel, toewijzing per rol, toevoegen en weghalen.
    app.dashboard.show_view("users")
    root.update()
    capture("werkruimtes-per-rol", scroll_fractie=0.55)

    # Echte afwijking: een bestand in de SSD-kopie wijzigen en er een bestand bij zetten.
    app.toon_dashboard(app.store.authenticate(admin["id"], "Beheer-Wachtwoord-1"))
    kopie_a = demo["ssd_a"] / "Pilot_draaidag_1" / "CAM-A-001"
    (kopie_a / "sidecar.xml").write_bytes(b"<clip><checksum>gewijzigd</checksum></clip>")
    (kopie_a / "ongeregistreerd.log").write_text("niet in het manifest", encoding="utf-8")
    app.dashboard.manifest_var.set(str(kopie_a / "WERDENS_MEDIA_SHA256.json"))
    app.dashboard.show_view("verify")
    app.dashboard.run_job_sync(
        lambda: verify_manifest(kopie_a / "WERDENS_MEDIA_SHA256.json"), job_type="verify")
    capture("afwijking")

    # Herstel: een ingest halverwege stoppen en daarna verdergaan waar hij gebleven was.
    derde = build_demo(demo_root, naam="CARD-C")
    stop = threading.Event()
    try:
        ingest_card(derde["card"], [derde["ssd_a"], derde["ssd_b"]], "CAM-A-003", "Draaidag herstel",
                    progress=lambda stand: stop.set() if stand["files_done"] >= 1 else None,
                    cancel_event=stop)
    except IngestCancelled:
        pass
    app.dashboard.upload_after_var.set(False)
    app.dashboard.ingest_vars["source"].set(str(derde["card"]))
    app.dashboard.ingest_vars["ssd_a"].set(str(derde["ssd_a"]))
    app.dashboard.ingest_vars["ssd_b"].set(str(derde["ssd_b"]))
    app.dashboard.ingest_vars["card_id"].set("CAM-A-003")
    app.dashboard.ingest_vars["production"].set("Draaidag herstel")
    app.dashboard.show_view("ingest")
    app.dashboard.run_job_sync(
        lambda: ingest_card(derde["card"], [derde["ssd_a"], derde["ssd_b"]], "CAM-A-003",
                            "Draaidag herstel"),
        job_type="ingest")
    capture("herstel", scroll_bottom=True, lees_verder=True)

    root.attributes("-topmost", False)
    dienst = getattr(app.dashboard, "_meldpunt_dienst", None)
    if dienst is not None:
        dienst.stop()
    app.queue.save()
    root.destroy()
    shutil.rmtree(data, ignore_errors=True)
    # Een eerlijke telling: zonder deze regel ziet een halve ronde er in het logboek hetzelfde uit
    # als een hele, en de schermafdrukstap in de pijplijn mag het uitbrengen niet stoppen.
    print(f"SCREENSHOTS {len(gemaakt)} schermen: {', '.join(gemaakt)}", flush=True)
    if len(gemaakt) < 16:
        print(f"LET OP: er zijn minder schermen vastgelegd dan verwacht ({len(gemaakt)} van 16+)",
              flush=True)
    return 0


def toon_werkruimtes(accounts_path: str | Path | None = None) -> int:
    """Laat zien welke werkruimtes er zijn en welke rollen ze mogen gebruiken."""
    pad = Path(accounts_path) if accounts_path else app_data_dir() / ACCOUNTS_NAME
    store = AccountsStore.load(pad)
    for regel in werkruimte_tabel(store):
        print(regel)
    print(f"\nin {pad}")
    return 0


def kiosk_geometrie(breedte: int, hoogte: int) -> str:
    """De venstermaat voor de kioskmodus: het hele scherm, linksboven vastgezet.

    Een onbruikbare maat (nul, negatief of geen getal) zou een onzichtbaar venster geven; dan
    valt de maat in één keer terug op 1024 bij 768, zodat de software altijd zichtbaar blijft.
    """
    bruikbaar = (isinstance(breedte, int) and not isinstance(breedte, bool) and breedte > 0
                 and isinstance(hoogte, int) and not isinstance(hoogte, bool) and hoogte > 0)
    if not bruikbaar:
        return "1024x768+0+0"
    return f"{int(breedte)}x{int(hoogte)}+0+0"


def zet_kiosk(root: tk.Tk) -> None:
    """Zet het venster vast op het hele scherm, zonder titelbalk en zonder afsluitknop.

    Bedoeld voor de appliance: de pc die alleen deze software doet. Er is geen windowmanager
    nodig; het venster krijgt zelf de schermgrootte en wordt zonder omlijsting getekend, zodat
    er geen knop is om het weg te klikken. Uit de kiosk komen kan alleen van buiten de app, via
    de onderhoudsconsole (op de appliance Ctrl+Alt+F2) — dat staat in de documentatie en op de
    schijf zelf. Lukt het vastzetten niet (een systeem zonder de nodige vensterfuncties), dan
    gaat de app gewoon door: een halve kiosk is beter dan een pc die niet opstart.

    De app zet zelf zijn eigen maat (het aanmeldscherm 900 bij 620, het dashboard een maat in het
    midden). Daarom wordt de schermmaat na elke wijziging opnieuw opgelegd: anders staat de kiosk
    straks in een hoekje van een zwart scherm. Zodra de maat klopt, gebeurt er niets meer, dus
    dit kan niet blijven herhalen.
    """
    doel = kiosk_geometrie(root.winfo_screenwidth(), root.winfo_screenheight())

    def vul_het_scherm(_gebeurtenis=None) -> None:
        try:
            if root.geometry() != doel:
                root.geometry(doel)
        except tk.TclError:
            return

    try:
        root.bind("<Configure>", vul_het_scherm)
    except tk.TclError:
        return
    for instelling, waarde in (("-topmost", True), ("-fullscreen", True)):
        try:
            root.attributes(instelling, waarde)
        except tk.TclError:
            continue
    try:
        root.overrideredirect(True)
    except tk.TclError:
        pass
    try:
        root.focus_force()
    except tk.TclError:
        pass
    vul_het_scherm()


def main(argv: list[str] | None = None) -> int:
    """Start de app; ``argv`` is de argumentenlijst zonder de programmanaam."""
    argumenten = list(sys.argv[1:] if argv is None else argv)
    if len(argumenten) == 2 and argumenten[0] == "--selftest":
        return run_selftest(argumenten[1])
    if len(argumenten) == 2 and argumenten[0] == "--screenshot":
        return run_screenshots(argumenten[1])
    if argumenten[:1] == ["--werkruimtes"]:
        return toon_werkruimtes(argumenten[1] if len(argumenten) > 1 else None)
    kiosk = "--kiosk" in argumenten
    root = tk.Tk()
    root.title("Werdens Media Media Ingest")
    if kiosk:
        zet_kiosk(root)
    App(root).start()
    root.mainloop()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
