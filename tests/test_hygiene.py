"""Bewaakt dat er geen losse rommel in de wortel van het project belandt.

Een proefrun schreef ooit het bestand `Tom` in de wortel: de uitvoer van
`accounts_sleutels.genereer_noodtoegang`, met een gebruikersnaam als pad in plaats van een
bestandspad, weggeschreven vanuit de map van het project. Dat is meegecommit en heeft maanden in
een publieke repo gestaan. Alleen de bestanden die er echt horen mogen hier staan; al het andere
hoort in een map of in een rommelmap buiten het project.
"""
from __future__ import annotations

import unittest
from pathlib import Path

WORTEL = Path(__file__).resolve().parents[1]

#: De bestanden die in de wortel horen. Een nieuw bestand hier toevoegen mag, maar met opzet:
#: staat het er niet in, dan is het bijna altijd een restje van een proefrun.
TOEGESTAAN = {
    ".gitignore",
    "CHANGELOG.md",
    "LICENSE.txt",
    "ONTWERP.md",
    "README.md",
    "bouwplan.html",
    "gebruikershandleiding.html",
    "main_gui.py",
    "werdens-media-logo.png",
    "werdens_media_ingest.py",
}

#: De mappen die in de wortel horen: de broncode plus de uitgangen van de pijplijn.
#: ``deploy`` hoort erbij: daarin staat wat er op een machine of schijf gezet wordt als de
#: software niet uit de bronmap loopt (de appliance-inrichting en de kiosk die de pc opstart).
TOEGESTANE_MAPPEN = {
    ".github",
    "__pycache__",
    "applicatie",
    "build",
    "deploy",
    "dist",
    "docs",
    "doorgifte",
    "download-run1",
    "downloaded",
    "formaten",
    "inname",
    "klant",
    "naslag",
    "opslag",
    "tests",
    "tools",
    "werkspoor",
}

#: Uitgangen die de pijplijn zelf in de wortel achterlaat (PyInstaller maakt zijn .spec daar).
TOEGESTANE_UITGANGEN = (".spec",)


class WortelHygieneTest(unittest.TestCase):
    def test_alleen_de_bekende_bestanden_in_de_wortel(self) -> None:
        gevonden = sorted(
            p.name for p in WORTEL.iterdir()
            if p.is_file() and not p.name.startswith(".")
        )
        onbekend = [n for n in gevonden
                    if n not in TOEGESTAAN
                    and not n.endswith(TOEGESTANE_UITGANGEN)]
        self.assertEqual(
            onbekend, [],
            "Deze bestanden horen niet in de wortel: "
            + ", ".join(onbekend)
            + ". Zet ze in een map, of laat de proefrun zijn uitvoer in een rommelmap buiten het "
              "project schrijven (`tempfile.mkdtemp`). Staat een bestand er met opzet, zet het dan "
              "in TOEGESTAAN in tests/test_hygiene.py met de reden erbij.")

    def test_geen_bestand_met_de_naam_van_een_gebruiker(self) -> None:
        # De noodtoegangsleutel hoort in de gegevensmap, nooit naast de software.
        verdacht = [p.name for p in WORTEL.iterdir()
                    if p.is_file() and p.suffix == "" and not p.name.startswith(".")]
        self.assertEqual(verdacht, [],
                         f"Bestanden zonder uitgang in de wortel: {verdacht}. Een "
                         "noodtoegangsleutel of een accountbestand hoort in de gegevensmap.")

    def test_alleen_de_bekende_mappen_in_de_wortel(self) -> None:
        gevonden = sorted(p.name for p in WORTEL.iterdir()
                          if p.is_dir() and not p.name.startswith("."))
        onbekend = [n for n in gevonden if n not in TOEGESTANE_MAPPEN]
        self.assertEqual(
            onbekend, [],
            "Deze mappen horen niet in de wortel: " + ", ".join(onbekend)
            + ". Een proefrun hoort zijn uitvoer in `tempfile.mkdtemp` te zetten en die zelf op te "
              "ruimen; staat een map er met opzet, zet hem dan in TOEGESTANE_MAPPEN hierboven.")

    def test_geen_naam_met_een_schuin_streep_erin(self) -> None:
        # Een pad dat als naam is gebruikt (`\home\...\gegevens`) is altijd een fout: de aanroeper
        # gaf een pad mee waar een naam hoort, en het bestand of de map belandt in de projectmap in
        # plaats van op zijn plaats. Dat is eerder gebeurd en viel toen niet op, want de andere
        # test keek alleen naar bestanden.
        verdacht = sorted(p.name for p in WORTEL.iterdir() if "\\" in p.name or "/" in p.name)
        self.assertEqual(verdacht, [],
                         f"Pad als naam in de wortel: {verdacht}. Gebruik `Path(...).name` of een "
                         "echt relatief pad.")


if __name__ == "__main__":
    unittest.main()
