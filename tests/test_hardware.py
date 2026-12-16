"""Tests voor groep O (500-boek 281-300): hardware-uitbreidingen."""
from __future__ import annotations

import tempfile
import unittest
from pathlib import Path

from werkspoor import hardware
def maak_boom(wortel: Path, paden: list[str]) -> None:
    for pad in paden:
        if pad.endswith("/"):
            (wortel / pad).mkdir(parents=True, exist_ok=True)
        else:
            doel = wortel / pad
            doel.parent.mkdir(parents=True, exist_ok=True)
            doel.write_text("", encoding="utf-8")


class TabelTest(unittest.TestCase):
    def test_precies_twintig_regels_met_de_nummers_van_groep_O(self) -> None:
        self.assertEqual([r["nummer"] for r in hardware.tabel()], list(range(281, 301)))

    def test_elke_regel_heeft_naam_soort_aansluiting_let_op_en_bron(self) -> None:
        for regel in hardware.tabel():
            with self.subTest(nummer=regel["nummer"]):
                for veld in ("naam", "soort", "aansluiting", "let_op", "bron"):
                    self.assertTrue(regel[veld], f"{veld} ontbreekt bij {regel['nummer']}")

    def test_de_mechanische_regels_staan_er_met_de_reden(self) -> None:
        mechanisch = {r["nummer"] for r in hardware.tabel() if not r["uitleesbaar"]}
        self.assertEqual(mechanisch, {290, 291, 296, 297})
        for regel in hardware.tabel():
            if not regel["uitleesbaar"]:
                self.assertIn("mechanische keuze", regel["bron"])

    def test_beschrijf_noemt_elk_onderdeel_en_elke_bron(self) -> None:
        tekst = hardware.beschrijf()
        for regel in hardware.tabel():
            self.assertIn(regel["naam"], tekst)
            self.assertIn(regel["bron"], tekst)


class ControleTest(unittest.TestCase):
    def setUp(self) -> None:
        self.wortel = Path(tempfile.mkdtemp())

    def test_gevonden_apparaten_worden_geteld(self) -> None:
        maak_boom(self.wortel, [
            "dev/input/event0", "dev/input/event1",
            "sys/bus/usb/devices/usb1", "sys/bus/usb/devices/usb2",
            "sys/class/power_supply/AC/", "sys/class/power_supply/BAT0/",
            "sys/class/thermal/thermal_zone0",
            "sys/class/hwmon/hwmon0",
            "sys/class/drm/card0-HDMI-A-1",
            "sys/block/sda/", "sys/block/nvme0n1/",
        ])
        uit = hardware.controleer(wortel=self.wortel)
        self.assertEqual(uit["input"]["aantal"], 2)
        self.assertEqual(uit["usb"]["aantal"], 2)
        self.assertEqual(uit["op-lader"]["aantal"], 2)
        self.assertEqual(uit["temp"]["aantal"], 1)
        self.assertEqual(uit["ventilator"]["aantal"], 1)
        self.assertEqual(uit["scherm"]["aantal"], 1)
        self.assertEqual(uit["schijf"]["aantal"], 2)
        for sleutel, waarde in uit.items():
            self.assertTrue(waarde["gevonden"], sleutel)

    def test_een_lege_boom_geeft_niets_gevonden_in_plaats_van_een_fout(self) -> None:
        uit = hardware.controleer(wortel=self.wortel)
        for sleutel, waarde in uit.items():
            self.assertFalse(waarde["gevonden"], sleutel)
            self.assertEqual(waarde["aantal"], 0)

    def test_een_enkele_schijf_is_geen_fout(self) -> None:
        maak_boom(self.wortel, ["sys/block/sda/"])
        uit = hardware.controleer(wortel=self.wortel)
        self.assertEqual(uit["schijf"], {"gevonden": True, "aantal": 1})


class AanbevelingTest(unittest.TestCase):
    def test_mechanische_keuzes_komen_in_de_aanbeveling(self) -> None:
        uit = hardware.aanbeveling(hardware.controleer(wortel=Path(tempfile.mkdtemp())))
        self.assertEqual([m["nummer"] for m in uit["mechanisch"]], [290, 291, 296, 297])
        self.assertIn("4 van de 20", uit["tekst"])

    def test_niet_te_controleren_wordt_apart_gemeld(self) -> None:
        uit = hardware.aanbeveling({"input": {"gevonden": None, "aantal": 0},
                                    "usb": {"gevonden": True, "aantal": 3}})
        self.assertEqual(uit["niet_te_controleren"], ["invoer"])


if __name__ == "__main__":
    unittest.main()
