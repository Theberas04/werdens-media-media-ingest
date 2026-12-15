"""Exercise the packaged Windows dashboard without modal dialogs."""
from __future__ import annotations

import json
import subprocess
import sys
import tempfile
from pathlib import Path


def main() -> int:
    if len(sys.argv) != 2:
        raise SystemExit("usage: smoke_gui_packaged.py path-to-dashboard.exe")
    executable = Path(sys.argv[1]).resolve(strict=True)
    with tempfile.TemporaryDirectory(prefix="wm-gui-smoke-") as temp:
        report_path = Path(temp) / "dashboard-selftest.json"
        process = subprocess.run(
            [str(executable), "--selftest", str(report_path)],
            check=False, timeout=180,
        )
        if not report_path.is_file():
            raise SystemExit(f"GUI selftest did not write its report (exit {process.returncode})")
        report = json.loads(report_path.read_text(encoding="utf-8"))
        expected = {
            "app_loaded": True,
            "login_screen": True,
            "status": "passed",
            "ingest_status": "verified",
            "verify_status": "verified",
            "upload_uploaded": 1,
            "upload_verified": "verified",
            "admin_navigation_buttons": 8,
        }
        if process.returncode != 0 or any(report.get(k) != v for k, v in expected.items()):
            raise SystemExit(f"GUI smoke test failed: {report}")
        for scherm in ("users", "settings", "onedrive", "audit"):
            if scherm not in report.get("admin_views", []):
                raise SystemExit(f"Beheerdersscherm ontbreekt: {scherm}")
        for scherm in ("users", "settings", "audit"):
            if scherm in report.get("operator_views", []):
                raise SystemExit(f"Operator heeft onterecht toegang tot {scherm}")
        print(json.dumps({key: report[key] for key in expected}, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
