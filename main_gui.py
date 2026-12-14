"""Entry point for the Werdens Media Media Ingest desktop dashboard."""
from __future__ import annotations

import hashlib
import json
import shutil
import sys
import tempfile
import time
import traceback
from pathlib import Path

import tkinter as tk

from dashboard_ui import APP_VERSION, VIEWS, MediaIngestDashboard
from werdens_media_ingest import ingest_card, verify_manifest

DEMO_FILES = {
    "PRIVATE/CLIPS/A001_C001_0601AB.mov": b"synthetic demo clip one" * 64,
    "PRIVATE/CLIPS/A001_C002_0601AB.mov": b"synthetic demo clip two" * 48,
    "PRIVATE/SOUND/A001_0001.wav": b"synthetic demo audio" * 24,
    "sidecar.xml": b"<clip><checksum>synthetic</checksum></clip>",
}


def _build_demo(base: Path) -> dict:
    """Create disposable synthetic card media; no camera or customer data."""
    card, ssd_a, ssd_b = base / "CARD-A", base / "SSD-A", base / "SSD-B"
    if base.exists():
        shutil.rmtree(base)
    for folder in (card, ssd_a, ssd_b):
        folder.mkdir(parents=True)
    for relative, payload in DEMO_FILES.items():
        target = card / relative
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_bytes(payload)
    return {"card": card, "ssd_a": ssd_a, "ssd_b": ssd_b}


def _demo_paths() -> Path:
    return Path(tempfile.gettempdir()) / "wm-dashboard-demo"


def run_selftest(report_path: str | Path) -> int:
    report_file = Path(report_path)
    report = {"version": APP_VERSION, "dashboard_loaded": False}
    root = None
    try:
        root = tk.Tk()
        root.withdraw()
        app = MediaIngestDashboard(root, test_mode=True)
        root.update_idletasks()
        report["dashboard_loaded"] = True
        report["views"] = [key for key, _label in VIEWS]
        report["navigation_buttons"] = len(app.nav_buttons)
        paths = _build_demo(_demo_paths())
        copied = app.run_job_sync(
            lambda: ingest_card(paths["card"], [paths["ssd_a"], paths["ssd_b"]],
                                "CAM-A-001", "Pilot draaidag 1"),
            job_type="ingest",
        )[1]
        manifest = Path(copied["destinations"][1]) / "WERDENS_MEDIA_SHA256.json"
        checked = app.run_job_sync(lambda: verify_manifest(manifest), job_type="verify")[1]
        report["ingest_status"] = copied["status"]
        report["verify_status"] = checked["status"]
        report["checked_files"] = checked["checked_files"]
        report["synthetic_sha256"] = hashlib.sha256(next(iter(DEMO_FILES.values()))).hexdigest()
        if report["navigation_buttons"] != len(VIEWS):
            raise AssertionError("Dashboard navigation mismatch")
        if report["ingest_status"] != "verified" or report["verify_status"] != "verified":
            raise AssertionError("Synthetic ingest/verification smoke test failed")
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
        report_file.parent.mkdir(parents=True, exist_ok=True)
        report_file.write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
    return code


def run_screenshots(out_dir: str | Path) -> int:
    """Render the real dashboard window per view and save PNG files."""
    from PIL import ImageGrab

    target_dir = Path(out_dir)
    target_dir.mkdir(parents=True, exist_ok=True)
    paths = _build_demo(_demo_paths())
    root = tk.Tk()
    app = MediaIngestDashboard(root, test_mode=True)
    root.deiconify()
    root.lift()
    root.attributes("-topmost", True)
    app.ingest_vars["source"].set(str(paths["card"]))
    app.ingest_vars["ssd_a"].set(str(paths["ssd_a"]))
    app.ingest_vars["ssd_b"].set(str(paths["ssd_b"]))
    app.ingest_vars["card_id"].set("CAM-A-001")
    app.ingest_vars["production"].set("Pilot draaidag 1")
    app.confirm_var.set(True)

    def capture(name: str, scroll_bottom: bool = False) -> str:
        if scroll_bottom:
            app.canvas.yview_moveto(1.0)
        for _ in range(6):
            root.update()
            root.update_idletasks()
        time.sleep(0.4)
        root.update()
        left, top = root.winfo_rootx(), root.winfo_rooty()
        width, height = root.winfo_width(), root.winfo_height()
        image = ImageGrab.grab(bbox=(left, top, left + width, top + height))
        destination = target_dir / f"dashboard-{name}.png"
        image.save(destination)
        print(f"SCREENSHOT {destination} {width}x{height} {destination.stat().st_size} bytes", flush=True)
        return str(destination)

    app.show_view("ingest")
    app._start_ingest()
    deadline = time.time() + 60
    while app.busy and time.time() < deadline:
        root.update()
        app.pump_jobs()
        time.sleep(0.1)
    root.update()
    if app.last_ingest is None:
        raise SystemExit("Screenshotmodus: de ingest leverde geen resultaat op")

    app.show_view("overview")
    capture("overzicht")
    app.show_view("ingest")
    capture("ingest")
    capture("resultaat", scroll_bottom=True)

    manifest_b = Path(app.last_ingest["destinations"][1]) / "WERDENS_MEDIA_SHA256.json"
    app.manifest_var.set(str(manifest_b))
    app.show_view("verify")
    app.run_job_sync(lambda: verify_manifest(manifest_b), job_type="verify")
    capture("controle")

    copy_a = paths["ssd_a"] / "Pilot_draaidag_1" / "CAM-A-001"
    (copy_a / "sidecar.xml").write_bytes(b"<clip><checksum>gewijzigd</checksum></clip>")
    (copy_a / "ongeregistreerd.log").write_text("niet in het manifest", encoding="utf-8")
    app.manifest_var.set(str(copy_a / "WERDENS_MEDIA_SHA256.json"))
    app.run_job_sync(lambda: verify_manifest(copy_a / "WERDENS_MEDIA_SHA256.json"), job_type="verify")
    capture("afwijking")

    root.attributes("-topmost", False)
    root.destroy()
    return 0


def main() -> int:
    if len(sys.argv) == 3 and sys.argv[1] == "--selftest":
        return run_selftest(sys.argv[2])
    if len(sys.argv) == 3 and sys.argv[1] == "--screenshot":
        return run_screenshots(sys.argv[2])
    MediaIngestDashboard().run()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
