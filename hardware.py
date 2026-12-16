"""Hardware-uitbreidingen: groep O van het 500-boek (opties 281-300).

Deze groep gaat over de kast om de machine heen: een aanraakscherm, een
barcodescanner, een labelprinter, een statuslamp, een tweede kaartlezer en ga zo
maar door. Voor elk stuk staat in de tabel wat het is, waar het op aansluit, waar
je op moet letten en waar dat vandaan komt.

Wat de software zelf kan, doet hij ook echt: `controleer()` kijkt in ``/sys`` en
``/dev`` wat er op *deze* machine werkelijk hangt (beeldschermen, invoerapparaten,
schijven, accu, temperatuursensoren, ventilatoren) en zegt per regel of iets
gevonden is, ontbreekt, of niet te controleren viel. Een regel wordt nooit stil
goedgekeurd: "weet ik niet" is een uitkomst.

De ``wortel`` van `controleer` is instelbaar zodat de proefopstelling een eigen
boom kan neerzetten; in het echt is dat ``/``.
"""
from __future__ import annotations

import platform
from pathlib import Path

#: De twintig uitbreidingen (281-300). `uitleesbaar` betekent: de software kan aan
#: deze machine zien of het er is. `soort` groepeert: beeld, invoer, uitvoer,
#: voeding, koeling, montage of veiligheid.
HARDWARE: dict[int, dict] = {
    281: {"naam": "Aanraakscherm", "soort": "invoer", "aansluiting": "video + usb",
          "let_op": "Een capacitief scherm met twee aanraakpunten is het minimum; "
                    "weerstandsaanraking werkt niet met handschoenen aan.",
          "uitleesbaar": True,
          "bron": "De invoerapparaten van de machine (/dev/input) — Linux, kernel-documentatie"},
    282: {"naam": "Toetsenbord", "soort": "invoer", "aansluiting": "usb of bluetooth",
          "let_op": "Een compact toetsenbord met een echte Escape-toets; een toetsenbord "
                    "zonder functietoetsen maakt sneltoetsen onmogelijk.",
          "uitleesbaar": True,
          "bron": "De invoerapparaten van de machine (/dev/input)"},
    283: {"naam": "Muis", "soort": "invoer", "aansluiting": "usb of bluetooth",
          "let_op": "In een kast is een trackball of aanraakpad beter dan een muis: "
                    "een muis heeft ruimte nodig om te bewegen.",
          "uitleesbaar": True,
          "bron": "De invoerapparaten van de machine (/dev/input)"},
    284: {"naam": "Barcode-scanner", "soort": "invoer", "aansluiting": "usb",
          "let_op": "Zet hem in de toetsenbordmodus en sluit de scan af met Enter; dan "
                    "werkt hij zonder stuurprogramma en zonder koppeling in de software.",
          "uitleesbaar": True,
          "bron": "De invoerapparaten van de machine (/dev/input)"},
    285: {"naam": "Labelprinter", "soort": "uitvoer", "aansluiting": "usb",
          "let_op": "Een printer met een eigen opdrachttaal (ZPL, EPL) is te gebruiken "
                    "zonder stuurprogramma; een gdi-printer vraagt een eigen programma.",
          "uitleesbaar": True,
          "bron": "De usb-apparaten van de machine (/sys/bus/usb)"},
    286: {"naam": "Statuslamp", "soort": "uitvoer", "aansluiting": "usb of gpio",
          "let_op": "Een lamp die zijn eigen kleur onthoudt na een herstart is te "
                    "vertrouwen; een lamp die je zelf moet aansturen niet.",
          "uitleesbaar": True,
          "bron": "De usb-apparaten van de machine (/sys/bus/usb)"},
    287: {"naam": "Noodaccu", "soort": "voeding", "aansluiting": "230 V of 12 V",
          "let_op": "Reken de overbrugtijd op het werkelijke verbruik, niet op het "
                    "opgegeven vermogen; een ingest van een halve kaart kan een kwartier duren.",
          "uitleesbaar": True,
          "bron": "De voedingen van de machine (/sys/class/power_supply)"},
    288: {"naam": "Temperatuursensor", "soort": "koeling", "aansluiting": "usb of intern",
          "let_op": "Meet de temperatuur van de schijven, niet van de kast; de schijven "
                    "worden het eerst te warm.",
          "uitleesbaar": True,
          "bron": "De sensoren van de machine (/sys/class/thermal, /sys/class/hwmon)"},
    289: {"naam": "Kastventilator", "soort": "koeling", "aansluiting": "intern",
          "let_op": "Zorg voor overdruk met een filter: aanzuigende lucht brengt stof mee, "
                    "en stof in een kaartlezer kost een kaart.",
          "uitleesbaar": True,
          "bron": "De ventilatoren van de machine (/sys/class/hwmon)"},
    290: {"naam": "Montagebeugel", "soort": "montage", "aansluiting": "—",
          "let_op": "Bevestig de kast met een beugel die ook zonder de kast op zijn plaats "
                    "blijft; een losse kast schuift bij elke kaartwissel.",
          "uitleesbaar": False,
          "bron": "Niet uit te lezen: dit is een mechanische keuze"},
    291: {"naam": "Kabelgoot", "soort": "montage", "aansluiting": "—",
          "let_op": "Leg de kaartlezerkabel apart van de netkabel, anders pikt de lezer "
                    "storing op tijdens het lezen.",
          "uitleesbaar": False,
          "bron": "Niet uit te lezen: dit is een mechanische keuze"},
    292: {"naam": "USB-hub", "soort": "montage", "aansluiting": "usb",
          "let_op": "Een hub met eigen voeding; een hub zonder voeding laat een kaartlezer "
                    "terugvallen op een lagere snelheid of valt helemaal weg.",
          "uitleesbaar": True,
          "bron": "De usb-boominformatie van de machine (/sys/bus/usb)"},
    293: {"naam": "Tweede kaartlezer", "soort": "invoer", "aansluiting": "usb",
          "let_op": "Zet de lezers op een eigen controller als het kan; twee kopieën "
                    "tegelijk over één usb-controller levert dezelfde doorvoer als één.",
          "uitleesbaar": True,
          "bron": "De schijven van de machine (/sys/block)"},
    294: {"naam": "Dockingstation", "soort": "montage", "aansluiting": "usb-c of thunderbolt",
          "let_op": "Let op welke poorten op de geluste doorgifte zitten: usb-poorten op een "
                    "dockingstation delen vaak één controller.",
          "uitleesbaar": True,
          "bron": "De usb-boominformatie van de machine (/sys/bus/usb)"},
    295: {"naam": "Tweede monitor", "soort": "beeld", "aansluiting": "hdmi of displayport",
          "let_op": "Een tweede scherm is handig voor het logboek naast het dashboard; de "
                    "software verdeelt zijn vensters niet zelf over twee schermen.",
          "uitleesbaar": True,
          "bron": "De beeldschermen van de machine (/sys/class/drm)"},
    296: {"naam": "Monitorstaander", "soort": "montage", "aansluiting": "vesa",
          "let_op": "Kies een staander met een vesa-maat die bij het scherm hoort; een "
                    "verkeerde maat laat het scherm scheef hangen.",
          "uitleesbaar": False,
          "bron": "Niet uit te lezen: dit is een mechanische keuze"},
    297: {"naam": "Kastslot", "soort": "veiligheid", "aansluiting": "—",
          "let_op": "Een slot op de kast houdt de SSD's binnen maar houdt een kaart niet "
                    "tegen: de kaart moet er juist in en uit.",
          "uitleesbaar": False,
          "bron": "Niet uit te lezen: dit is een mechanische keuze"},
    298: {"naam": "RFID-lezer", "soort": "invoer", "aansluiting": "usb",
          "let_op": "Een lezer die zich als toetsenbord gedragt werkt zonder koppeling; "
                    "een lezer met een eigen protocol vraagt een eigen programma.",
          "uitleesbaar": True,
          "bron": "De invoerapparaten van de machine (/dev/input)"},
    299: {"naam": "Toetsenbordverlichting", "soort": "invoer", "aansluiting": "usb",
          "let_op": "Verlichting die op de usb-voeding van de hub meelift, dooft bij een "
                    "spanningsdip samen met de kaartlezer.",
          "uitleesbaar": True,
          "bron": "De usb-apparaten van de machine (/sys/bus/usb)"},
    300: {"naam": "Noodstop", "soort": "veiligheid", "aansluiting": "usb of 230 V",
          "let_op": "Een echte noodstop valt de machine af, niet de software. Noem het bij "
                    "de installatie geen noodstop als het een schakelaar in het netsnoer is.",
          "uitleesbaar": True,
          "bron": "De voedingen van de machine (/sys/class/power_supply)"},
}

#: Welke map te bekijken voor welk antwoord.
_RADEN = {
    "input": ("invoer", "De invoerapparaten (/dev/input)"),
    "usb": ("usb", "De usb-apparaten (/sys/bus/usb/devices)"),
    "op-lader": ("accu", "De voedingen (/sys/class/power_supply)"),
    "temp": ("temperatuur", "De warmtesensoren (/sys/class/thermal)"),
    "ventilator": ("ventilator", "De ventilatoren (/sys/class/hwmon)"),
    "scherm": ("beeldscherm", "De beeldschermen (/sys/class/drm)"),
    "schijf": ("schijf", "De schijven (/sys/block)"),
}


def _tel(wortel: Path, pad: str, patroon: str = "*") -> int:
    doel = wortel / pad.strip("/")
    if not doel.is_dir():
        return 0
    try:
        return sum(1 for _ in doel.glob(patroon))
    except OSError:
        return 0


def controleer(*, wortel: str | Path = "/") -> dict:
    """Kijk wat er op deze machine werkelijk hangt.

    Elke uitkomst is 'gevonden', 'niet gevonden' of 'niet te controleren'. Wat het
    besturingssysteem niet aanbiedt, wordt eerlijk als 'niet te controleren'
    gemeld in plaats van als ontbrekend.
    """
    wortel = Path(wortel)
    is_linux = platform.system() == "Linux" or (wortel / "sys").is_dir() or wortel != Path("/")
    uit: dict[str, dict] = {}

    def noteer(sleutel: str, aantal: int) -> None:
        uit[sleutel] = ({"gevonden": True, "aantal": aantal} if aantal else
                        {"gevonden": False, "aantal": 0})

    if not is_linux and wortel == Path("/"):
        # Op Windows is er geen /sys: zeg dat, in plaats van alles 'ontbreekt' te noemen.
        for sleutel in _RADEN:
            uit[sleutel] = {"gevonden": None, "aantal": 0,
                            "opmerking": "Dit systeem heeft geen /sys; tel de apparaten "
                                         "in Apparaatbeheer."}
        return uit

    noteer("input", _tel(wortel, "dev/input", "event*"))
    noteer("usb", _tel(wortel, "sys/bus/usb/devices", "usb*"))
    noteer("op-lader", _tel(wortel, "sys/class/power_supply"))
    noteer("temp", _tel(wortel, "sys/class/thermal", "thermal_zone*"))
    noteer("ventilator", _tel(wortel, "sys/class/hwmon"))
    noteer("scherm", _tel(wortel, "sys/class/drm", "card*-*"))
    noteer("schijf", _tel(wortel, "sys/block", "sd*") + _tel(wortel, "sys/block", "nvme*"))
    return uit


def aanbeveling(uitslag: dict) -> dict:
    """Wat moet Tom kopen of nakijken, en wat blijft een mechanische keuze?

    De mechanische regels (beugel, kabelgoot, staander, slot) zijn nooit uit te lezen:
    die blijven altijd 'zelf beslissen'.
    """
    mechanisch = [{"nummer": nummer, "naam": info["naam"], "let_op": info["let_op"]}
                  for nummer, info in sorted(HARDWARE.items()) if not info["uitleesbaar"]]
    onbekend = sorted({_RADEN[sleutel][0] for sleutel, waarde in uitslag.items()
                       if waarde.get("gevonden") is None and sleutel in _RADEN})
    return {"mechanisch": mechanisch, "niet_te_controleren": onbekend,
            "tekst": (f"{len(mechanisch)} van de {len(HARDWARE)} onderdelen zijn een "
                      "mechanische keuze en niet uit te lezen; de rest is met "
                      "--hardware-controle na te gaan.")}


def tabel() -> list[dict]:
    """De twintig uitbreidingen op een rij, gesorteerd op nummer."""
    return [{"nummer": nummer, **info} for nummer, info in sorted(HARDWARE.items())]


def beschrijf() -> str:
    """Een leesbare tabel voor op de opdrachtregel."""
    regels = ["Hardware-uitbreidingen (500-boek 281-300)", ""]
    for regel in tabel():
        merk = "uit te lezen" if regel["uitleesbaar"] else "mechanische keuze"
        regels.append(f"{regel['nummer']:>3}  {regel['naam']:<22} {regel['soort']:<10} {merk}")
        regels.append(f"     Aansluiting: {regel['aansluiting']}")
        regels.append(f"     Let op: {regel['let_op']}")
        regels.append(f"     Bron: {regel['bron']}")
    return "\n".join(regels)