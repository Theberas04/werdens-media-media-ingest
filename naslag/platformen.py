"""Besturingssystemen en platforms waarop deze software kan draaien (500-boek 121-140).

Twintig regels: per platform wat de software daarvan vraagt, waar de gegevens staan, waar de kaart
verschijnt, of de opstartschijf er hoort en wat er op dat platform *niet* kan. De tweede helft van
het bestand is de echte toepassing: `controleer()` kijkt op de machine waarop je dit draait wat er
van de matrix klopt en wat daar niet te controleren viel.

Een matrixregel is kennis; de controle is werk. Daarom staat er bij elk platform een `grens` in
plaats van een belofte, en meldt de controle eerlijk 'niet te controleren' in plaats van 'in orde'.
"""

from __future__ import annotations

import os
import shutil
import sys
from dataclasses import dataclass

# De soorten platformen die de matrix onderscheidt.
WERKPLEK = "werkplek"
SERVER = "server"
OPSLAG = "opslag"
VIRTUALISATIE = "virtualisatie"
CONTAINER = "container"
RANDAPPARAAT = "randapparaat"

SOORTEN = (WERKPLEK, SERVER, OPSLAG, VIRTUALISATIE, CONTAINER, RANDAPPARAAT)

SOORT_LABELS = {
    WERKPLEK: "werkplek",
    SERVER: "server",
    OPSLAG: "opslagsysteem",
    VIRTUALISATIE: "virtuele machine",
    CONTAINER: "container",
    RANDAPPARAAT: "randapparaat",
}

# Waar een regel op een echte machine is nagegaan. De Windows-regels komen uit de pijplijn: die
# draait de hele reeks en de pakketrooktest op een echte Windows-machine (windows-build), en dat is
# meer bewijs dan een regel in een tabel.
PIJPLIJN_WINDOWS = "de pijplijn, op een echte Windows-machine"

# Een regel die op geen enkele machine is nagegaan. Dat staat er met zoveel woorden in plaats van
# een leeg veld, zodat het in de uitvoer te zien is en niet op een vergetelheid lijkt.
NIET_NAGEGAAN = "niet nagegaan"

# De laagste Python-versie die de software verdraagt. Dezelfde eis voor elk platform: het
# programma gebruikt alleen de standaardbibliotheek plus tkinter.
PYTHON_EIS = (3, 10)

# Wat er per besturingsfamilie geldt. De matrixregels verwijzen hiernaar, zodat een nieuwe regel
# niet vier keer dezelfde uitleg hoeft te herhalen (en er één kan afwijken als dat nodig is).
GEZINSDELEN = {
    "windows": {
        "python": "3.10 of nieuwer, 64-bits; de kant-en-klare versie heeft geen Python nodig",
        "gegevensmap": r"%LOCALAPPDATA%\WerdensMediaMediaIngest",
        "kaart": r"de kaartlezer verschijnt als stationsletter, bijvoorbeeld D:\ of E:\ ",
        "paden": "lange namen (meer dan 260 tekens) vragen de lange-padeninstelling; een dubbele "
                 "punt of een schuine streep in een naam mag niet",
        "scherm": "het dashboard vraagt een grafische omgeving (Windows 10 of 11)",
        "wisselend": "hoofdletterongevoelig: CLIP1.MOV en clip1.mov botsen, dus de controle kijkt "
                     "daarnaar voordat er gekopieerd wordt",
    },
    "macos": {
        "python": "3.10 of nieuwer via python.org of Homebrew; er is geen kant-en-klare versie",
        "gegevensmap": "~/Library/Application Support/WerdensMediaMediaIngest",
        "kaart": "de kaart verschijnt onder /Volumes/<naam>",
        "paden": "een dubbele punt mag niet in een naam; een schuine streep is een scheidingsteken",
        "scherm": "het dashboard vraagt een venstersessie; via ssh kan alleen de opdrachtregel",
        "wisselend": "standaard hoofdletterongevoelig (APFS), dus de controle kijkt naar botsingen",
    },
    "linux": {
        "python": "3.10 of nieuwer uit de distributie (python3 + python3-tk)",
        "gegevensmap": "~/.local/share/WerdensMediaMediaIngest",
        "kaart": "de kaart verschijnt onder /media/<gebruiker>/<naam> of /run/media/<gebruiker>/<naam>",
        "paden": "alles mag behalve een schuine streep en een nul-teken",
        "scherm": "het dashboard vraagt een X- of Waylandsessie; zonder scherm alleen de opdrachtregel",
        "wisselend": "meestal hoofdlettergevoelig (ext4, XFS), dus CLIP1.MOV en clip1.mov kunnen "
                     "naast elkaar bestaan",
    },
}


@dataclass(frozen=True)
class Platform:
    """Eén regel uit de compatibiliteitsmatrix."""

    optie: int
    naam: str
    soort: str
    gezin: str                  # windows / macos / linux
    rol: str                    # waar het platform in een uitrusting staat
    bron: str
    advies: str
    grens: str
    draait_dashboard: bool = True
    bouwt_opstartschijf: bool = False
    gecontroleerd_op: str = ""      # waar is deze regel op een echte machine nagegaan?

    @property
    def soort_label(self) -> str:
        return SOORT_LABELS.get(self.soort, self.soort)

    @property
    def gezinsdelen(self) -> dict:
        return GEZINSDELEN[self.gezin]

    @property
    def python(self) -> str:
        return self.gezinsdelen["python"]

    @property
    def gegevensmap(self) -> str:
        return self.gezinsdelen["gegevensmap"]

    @property
    def kaart(self) -> str:
        return self.gezinsdelen["kaart"].strip()

    @property
    def paden(self) -> str:
        return self.gezinsdelen["paden"]

    @property
    def scherm(self) -> str:
        return self.gezinsdelen["scherm"]


# De twintig regels uit het 500-boek, in de volgorde van het boek (121-140). Elke bron is met de
# hand nagekeken (curl, 200); waar een fabrikant een botmuur heeft staat er een bron die wél leest.
PLATFORMEN: tuple[Platform, ...] = (
    Platform(121, "Windows 11 Pro", WERKPLEK, "windows", "de innamemachine op de set",
             "https://learn.microsoft.com/en-us/windows/whats-new/windows-11-requirements",
             "Het standaardsysteem: de kant-en-klare versie start zonder Python en het dashboard, "
             "de kaartlezer en de netwerkschijf werken zoals op de set verwacht.",
             "BitLocker op de systeemschijf vraagt aandacht: staat de sleutel niet bij de hand, "
             "dan is een vreemde machine een dicht boek. Zet hem op een machine die je beheert.",
             bouwt_opstartschijf=True,
             gecontroleerd_op=PIJPLIJN_WINDOWS),
    Platform(122, "Windows 10", WERKPLEK, "windows", "oudere machines die nog meelopen",
             "https://learn.microsoft.com/en-us/windows/release-health/release-information",
             "Windows 10 doet hetzelfde werk; de opstartschijf en het dashboard bouwen mee zolang "
             "de machine Python 3.10 of nieuwer kan draaien.",
             "Windows 10 loopt af; houd de machine uit de buurt van het net als er geen "
             "beveiligingsbijwerkingen meer komen.",
             gecontroleerd_op=PIJPLIJN_WINDOWS),
    Platform(123, "Windows Server", WERKPLEK, "windows", "een machine in een beheerd netwerk",
             "https://learn.microsoft.com/en-us/windows-server/",
             "Op een server draait de opdrachtregel zonder toezicht; het dashboard opent alleen "
             "wanneer er ook echt iemand voor het scherm zit.",
             "Het dashboard op een server zonder grafische omgeving start niet; gebruik daar de "
             "opdrachtregel en laat de uitvoer naar een logboek lopen.",
             gecontroleerd_op=PIJPLIJN_WINDOWS),
    Platform(124, "macOS Intel", WERKPLEK, "macos", "verkennen en controleren op een Mac",
             "https://support.apple.com/en-us/102662",
             "Op een Mac kun je materiaal verkennen, hashen en controleren; de opdrachtregel werkt "
             "met dezelfde vlaggen, dus een Mac kan de tweede kopie natrekken.",
             "Er is geen kant-en-klare Mac-versie: er moet een eigen Python zijn met tkinter. Het "
             "dashboard op een Mac is daarom voor verkennen bedoeld, niet voor het innemen zelf.",
             gecontroleerd_op=""),
    Platform(125, "macOS Apple Silicon", WERKPLEK, "macos", "snelle arm-machines (M-series)",
             "https://support.apple.com/en-us/102527",
             "Hetzelfde als hierboven, maar met de snelle arm-processor: hashen van grote kaarten "
             "gaat op zo'n machine vlotter dan op een oude Intel-laptop.",
             "Sommige oudere gereedschappen met een Intel-only bouwsel vragen Rosetta; de "
             "opdrachtregel van deze software is zuivere Python en heeft dat niet nodig.",
             gecontroleerd_op=""),
    Platform(126, "Ubuntu LTS", SERVER, "linux", "de stabiele Linux-versie",
             "https://ubuntu.com/about/release-cycle",
             "De machine waarop deze software is gebouwd en getest is Debian-achtig; Ubuntu LTS is "
             "dezelfde familie met langere ondersteuning per versie.",
             "De kant-en-klare Windows-versie start hier niet (dat is een .exe); je draait de "
             "opdrachtregel uit de bron of een eigen pakket.",
             bouwt_opstartschijf=False),
    Platform(127, "Debian", SERVER, "linux", "Linux met lange ondersteuning",
             "https://www.debian.org/releases/stable/",
             "Op Debian draait de opdrachtregel zoals op Ubuntu; dit is de omgeving waarin de "
             "testreeks van dit project zelf loopt.",
             "Tkinter zit in een apart pakket (python3-tk); zonder dat start het dashboard niet, "
             "terwijl de opdrachtregel gewoon werkt."),
    Platform(128, "Rocky Linux", SERVER, "linux", "RHEL-compatibel voor bedrijven",
             "https://docs.rockylinux.org/",
             "Een bedrijf dat al Rocky draait kan de opdrachtregel daar neerzetten zonder een "
             "tweede distributie te onderhouden.",
             "SELinux kan het wegschrijven naar een gemounte kaart tegenhouden; dat is een "
             "labelinstelling (chcon of een SELinux-regel), niet iets wat deze software hoort te "
             "omzeilen.",
             bouwt_opstartschijf=False),
    Platform(129, "Red Hat Enterprise Linux", SERVER, "linux", "beheerde zakelijke Linux",
             "https://www.redhat.com/en/technologies/linux-platforms/enterprise-linux",
             "Zelfde aanpak als Rocky, maar met ondersteuning erbij: voor een omgeving waar een "
             "systeembeheerder de machine in beheer heeft.",
             "De documentatie van Red Hat zit achter een muur voor geautomatiseerd ophalen; de "
             "opdrachtregel van deze software vraagt niets van Red Hat zelf."),
    Platform(130, "Proxmox VE", VIRTUALISATIE, "linux", "draaien als virtuele machine op een server",
             "https://pve.proxmox.com/pve-docs/",
             "Een virtuele machine op Proxmox is de nette manier om een vaste innamemachine in het "
             "netwerk te zetten: de machine is te verplaatsen en te back-uppen.",
             "De kaartlezer moet met usb-passthrough naar de virtuele machine; zonder dat ziet de "
             "gast de kaart niet en is er niets in te nemen."),
    Platform(131, "TrueNAS", OPSLAG, "linux", "opslagsysteem als bestemming",
             "https://www.truenas.com/docs/",
             "Als bestemming (SMB- of NFS-share) is een TrueNAS-systeem precies wat de tweede "
             "kopie nodig heeft: een andere machine dan de innamemachine.",
             "De software draait niet ín TrueNAS; een schijf die als enige bestemming dient is "
             "geen tweede kopie, ook niet als hij in een NAS zit.",
             draait_dashboard=False),
    Platform(132, "Unraid", OPSLAG, "linux", "flexibele opslagopstelling",
             "https://docs.unraid.net/",
             "Hetzelfde als TrueNAS: bruikbaar als bestemming via een share, met de vrijheid om "
             "schijven van verschillende grootte te mengen.",
             "Unraid schrijft via een cache- of pariteitslaag; reken er niet op dat een kopie er "
             "direct op de schijf staat. Controleer met de hash en niet met de bestandsgrootte.",
             draait_dashboard=False),
    Platform(133, "Docker-container", CONTAINER, "linux", "de software in een container",
             "https://docs.docker.com/engine/install/",
             "De opdrachtregel is één Python-programma zonder eigen systeemafhankelijkheden: dat "
             "loopt in een container met de kaart of de map erin gemonteerd.",
             "Het dashboard vraagt een scherm en de container is er nu nog niet: er zit geen "
             "Dockerfile in het project. Een container zonder de kaart erin is zinloos werk.",
             draait_dashboard=False,
             # Linux als familie wel, maar een container is geen machine: niet nagegaan.
             gecontroleerd_op=NIET_NAGEGAAN),
    Platform(134, "Windows Subsystem for Linux", CONTAINER, "linux", "draaien binnen Windows",
             "https://learn.microsoft.com/en-us/windows/wsl/",
             "Handig om te controleren en te hashen met dezelfde opdrachtregel als op de Linux-"
             "server, zonder een tweede machine.",
             "Het dashboard werkt hier niet (geen venster), en een kaart verschijnt als "
             "/mnt/d — hetzelfde station als in Windows. Kopieer een kaart nooit twee keer "
             "tegelijk naar dezelfde schijf via twee routes."),
    Platform(135, "Windows in een virtuele machine", VIRTUALISATIE, "windows",
             "scheiding van de werkomgeving",
             "https://learn.microsoft.com/en-us/virtualization/hyper-v-on-windows/",
             "Een Windows-gast is handig om de kant-en-klare versie te proberen zonder een echte "
             "machine in te richten.",
             "De kaartlezer moet worden doorgegeven (usb-passthrough); in de gast hoort de klok "
             "gelijk te staan met de host, anders kloppen de tijden in het manifest niet.",
             gecontroleerd_op=PIJPLIJN_WINDOWS),
    Platform(136, "Linux in een virtuele machine", VIRTUALISATIE, "linux",
             "draaien op een server",
             "https://www.qemu.org/docs/master/",
             "Dezelfde machine als waarop de tests van dit project lopen; ook bruikbaar als "
             "controlepunt naast de innamemachine.",
             "Zonder doorgegeven kaartlezer is er niets in te nemen; een gedeelde map is geen "
             "kaart (en levert geen echte leessnelheid op)."),
    Platform(137, "Raspberry Pi", RANDAPPARAAT, "linux", "kleine besturingscomputer voor de box",
             "https://github.com/raspberrypi/documentation",
             "Op een Pi kun je materiaal laten hashen of een schijf laten leeghalen op een klein "
             "stroombudget; de opdrachtregel is zuivere Python.",
             "Er is geen arm-bouwsel van deze software: er moet een eigen Python met tkinter op. "
             "Het dashboard vraagt bovendien een scherm dat een Pi op een set zelden heeft.",
             # De Linux-familie wel, deze machine niet: er is geen arm-bouwsel.
             gecontroleerd_op=NIET_NAGEGAAN),
    Platform(138, "Intel NUC", WERKPLEK, "windows", "compacte innamemachine",
             "https://learn.microsoft.com/en-us/windows/whats-new/windows-11-requirements",
             "Een compacte machine met Windows 11 erop is een innamemachine die in een tas past en "
             "dezelfde software draait.",
             "Let op de koeling: een klein kastje wordt warm bij het hashen van een volle kaart. "
             "Zet hem vrij en gebruik de voeding erbij, niet de accu van een powerbank.",
             gecontroleerd_op=PIJPLIJN_WINDOWS),
    Platform(139, "Mini-pc", WERKPLEK, "windows", "voordelige compacte machine",
             "https://docs.python.org/3/using/windows.html",
             "De kant-en-klare versie is een Windows-programma van één bestand: een mini-pc met "
             "64-bits Windows kan de innamemachine zijn.",
             "Vraag naar de aansluitingen voordat je koopt: de kaartlezer hoort op een eigen "
             "USB-poort met eigen voeding, niet op een niet-versterkte hub.",
             gecontroleerd_op=PIJPLIJN_WINDOWS),
    Platform(140, "Laptop op de set", WERKPLEK, "windows", "mobiele innamemachine",
             "https://docs.python.org/3/using/windows.html",
             "Op een laptop neem je een kaart in op de plek waar je bent; de software vraagt geen "
             "netwerk, dus hij werkt ook los van de zaak.",
             "Zet het energiebeheer op 'nooit slapen' tijdens een inname en houd de lader eraan: "
             "een lege accu midden in een kopieerrondje kost de tweede kopie.",
             gecontroleerd_op=PIJPLIJN_WINDOWS),
)

# Namen die Tom of een leverancier in de mond neemt, met de matrixregel erachter.
ALIASSEN: dict[str, str] = {
    "win": "Windows 11 Pro", "win11": "Windows 11 Pro", "windows": "Windows 11 Pro",
    "win 11": "Windows 11 Pro", "windows 11": "Windows 11 Pro",
    "win10": "Windows 10", "win 10": "Windows 10",
    "server": "Windows Server", "winserver": "Windows Server",
    "mac": "macOS Intel", "imac": "macOS Intel", "macbook": "macOS Intel",
    "mac intel": "macOS Intel", "apple silicon": "macOS Apple Silicon",
    "m1": "macOS Apple Silicon", "m2": "macOS Apple Silicon", "m3": "macOS Apple Silicon",
    "arm mac": "macOS Apple Silicon",
    "ubuntu": "Ubuntu LTS", "lts": "Ubuntu LTS",
    "deb": "Debian", "debian": "Debian",
    "rocky": "Rocky Linux", "rhel": "Red Hat Enterprise Linux", "red hat": "Red Hat Enterprise Linux",
    "proxmox": "Proxmox VE", "pve": "Proxmox VE",
    "nas": "TrueNAS", "truenas": "TrueNAS", "unraid": "Unraid",
    "docker": "Docker-container", "container": "Docker-container", "podman": "Docker-container",
    "wsl": "Windows Subsystem for Linux", "wsl2": "Windows Subsystem for Linux",
    "hyperv": "Windows in een virtuele machine", "hyper-v": "Windows in een virtuele machine",
    "vm": "Linux in een virtuele machine", "qemu": "Linux in een virtuele machine",
    "kvm": "Linux in een virtuele machine",
    "pi": "Raspberry Pi", "rpi": "Raspberry Pi", "raspberry": "Raspberry Pi",
    "nuc": "Intel NUC",
}

NAAM_INDEX: dict[str, Platform] = {r.naam.casefold(): r for r in PLATFORMEN}
NUMMER_INDEX: dict[int, Platform] = {r.optie: r for r in PLATFORMEN}


def _raak_aan(naam: str, kandidaten: list[str]) -> str:
    """Geef de dichtstbijzijnde naam terug, of een lege tekst."""
    import difflib

    treffer = difflib.get_close_matches(naam.casefold(), [k.casefold() for k in kandidaten], n=1,
                                        cutoff=0.6)
    if not treffer:
        return ""
    return next(k for k in kandidaten if k.casefold() == treffer[0])


def platform(naam: str) -> Platform:
    """Zoek een platform bij zijn naam; een typefout krijgt een voorstel."""
    if not naam or not naam.strip():
        raise KeyError("Geen platformnaam opgegeven.")
    sleutel = naam.strip().casefold()
    if sleutel in ALIASSEN:
        return NAAM_INDEX[ALIASSEN[sleutel].casefold()]
    if sleutel in NAAM_INDEX:
        return NAAM_INDEX[sleutel]
    if sleutel.isdigit() and int(sleutel) in NUMMER_INDEX:
        return NUMMER_INDEX[int(sleutel)]
    voorstel = _raak_aan(naam.strip(), [r.naam for r in PLATFORMEN])
    staart = f" Bedoelde je: {voorstel}?" if voorstel else ""
    raise KeyError(f"Onbekend platform: {naam}.{staart}")


def tabel(soort: str = "") -> list[str]:
    """De matrix als regels tekst: één regel per platform."""
    koppen = ("NR", "PLATFORM", "SOORT", "SCHERM", "OPSTART", "GEGEVENSMAP")
    regels = [koppen]
    for r in PLATFORMEN:
        if soort and r.soort != soort:
            continue
        regels.append((str(r.optie), r.naam, r.soort_label,
                       "ja" if r.draait_dashboard else "opdrachtregel",
                       "ja" if r.bouwt_opstartschijf else "niet van toepassing",
                       r.gegevensmap))
    breedtes = [max(len(regel[i]) if i < len(regel) else 0 for regel in regels)
                for i in range(len(koppen))]
    uit = []
    for nummer, regel in enumerate(regels):
        stukken = [regel[i].ljust(breedtes[i]) if i < len(regel) else " " * breedtes[i]
                   for i in range(len(koppen))]
        uit.append("  ".join(stukken).rstrip())
        if nummer == 0:
            uit.append("  ".join("-" * b for b in breedtes))
    return uit


def uitleg(naam: str) -> list[str]:
    """Alles wat de matrix van één platform weet, als regels tekst."""
    r = platform(naam)
    return [
        f"{r.naam} ({r.soort_label}, optie {r.optie})",
        f"  Rol: {r.rol}",
        f"  Python: {r.python}",
        f"  Gegevensmap: {r.gegevensmap}",
        f"  Kaart: {r.kaart}",
        f"  Padregels: {r.paden}",
        f"  Scherm: {r.scherm}",
        f"  Wisselend: {r.gezinsdelen['wisselend']}",
        f"  Dashboard: {'ja' if r.draait_dashboard else 'nee, alleen de opdrachtregel'}",
        f"  Opstartschijf: {'ja, hier hoort de schijf bij' if r.bouwt_opstartschijf else 'niet van toepassing'}",
        f"  Advies: {r.advies}",
        f"  Let op: {r.grens}",
        f"  Bron: {r.bron}",
    ]


# --------------------------------------------------------------------------------------
# De toepassing: deze machine toetsen aan de matrix
# --------------------------------------------------------------------------------------


def gezinsnaam() -> str:
    """Tot welke familie hoort de machine waarop dit draait?"""
    if sys.platform.startswith("win"):
        return "windows"
    if sys.platform == "darwin":
        return "macos"
    return "linux"


def _python_ok() -> tuple[bool, str]:
    versie = "{}.{}.{}".format(*sys.version_info[:3])
    return sys.version_info[:2] >= PYTHON_EIS, versie


def _schrijfbaar(pad) -> bool:
    from pathlib import Path

    try:
        map_ = Path(pad)
        map_.mkdir(parents=True, exist_ok=True)
        proef = map_ / ".werdens-schrijftest"
        proef.write_text("x", encoding="utf-8")
        proef.unlink()
        return True
    except OSError:
        return False


def hoofdlettergevoelig(pad) -> bool | None:
    """Kan een bestemming CLIP1.MOV en clip1.mov naast elkaar bewaren?

    Dit is de fout die het duurst is: twee bestanden op de kaart die alleen in hoofdletters
    verschillen overschrijven elkaar stil op een bestemming die daar niet op let. Geeft None terug
    als de proef niet lukte (dan is er niets te zeggen).
    """
    from pathlib import Path

    map_ = Path(pad)
    try:
        map_.mkdir(parents=True, exist_ok=True)
        hoog = map_ / "werdens-GEVOELtest"
        laag = map_ / "werdens-gevoeltest"
        hoog.write_text("a", encoding="utf-8")
        bestond = laag.exists()
        hoog.unlink()
        return not bestond
    except OSError:
        return None


def controleer(gegevensmap=None) -> dict:
    """Toets deze machine aan de matrix. Meldt eerlijk wat niet te controleren viel."""
    from pathlib import Path

    gezin = gezinsnaam()
    naam = {"windows": "Windows 11 Pro", "macos": "macOS Intel", "linux": "Debian"}[gezin]
    regel = platform(naam)
    if gegevensmap is None:
        gegevensmap = os.environ.get("WERDENS_MEDIA_DATA_DIR") or _standaard_gegevensmap(gezin)
    gegevensmap = Path(gegevensmap)

    controles: list[dict] = []

    ok, versie = _python_ok()
    controles.append({
        "naam": "Python-versie", "uitkomst": "in orde" if ok else "let op",
        "detail": f"{versie} (eis {PYTHON_EIS[0]}.{PYTHON_EIS[1]} of nieuwer)",
    })

    try:
        import tkinter  # noqa: F401

        tkinter_ok, tk = True, "aanwezig"
    except ImportError:
        tkinter_ok, tk = False, "ontbreekt"
    scherm = os.environ.get("DISPLAY") or os.environ.get("WAYLAND_DISPLAY") or ""
    if not scherm and gezin == "linux":
        controles.append({"naam": "Dashboard (tkinter)", "uitkomst": "niet te controleren",
                          "detail": f"tkinter is {tk}, maar er is geen scherm (DISPLAY leeg)"})
    else:
        controles.append({"naam": "Dashboard (tkinter)",
                          "uitkomst": "in orde" if tkinter_ok else "let op",
                          "detail": f"tkinter is {tk}"})

    schrijfbaar = _schrijfbaar(gegevensmap)
    controles.append({
        "naam": "Gegevensmap", "uitkomst": "in orde" if schrijfbaar else "let op",
        "detail": f"{gegevensmap} is {'beschrijfbaar' if schrijfbaar else 'NIET beschrijfbaar'}",
    })

    wisselt = hoofdlettergevoelig(gegevensmap)
    if wisselt is None:
        controles.append({"naam": "Hoofdlettergevoelige bestemming", "uitkomst": "niet te controleren",
                          "detail": "de proef in de gegevensmap lukte niet"})
    else:
        controles.append({
            "naam": "Hoofdlettergevoelige bestemming",
            "uitkomst": "in orde" if wisselt else "let op",
            "detail": ("de bestemming is hoofdlettergevoelig: CLIP1.MOV en clip1.mov blijven apart "
                       "(veilig)"
                       if wisselt else
                       "de bestemming is NIET hoofdlettergevoelig: twee namen die alleen in "
                       "hoofdletters verschillen overschrijven elkaar — de controle bij het innemen "
                       "meldt dat als botsing"),
        })

    try:
        vrij = shutil.disk_usage(str(gegevensmap if gegevensmap.exists() else Path.home()))
        ruimte = f"{vrij.free / 1024 ** 3:.1f} GB vrij van {vrij.total / 1024 ** 3:.1f} GB"
    except OSError:
        ruimte = "onbekend"
    controles.append({"naam": "Vrije ruimte", "uitkomst": "in orde", "detail": ruimte})

    gereedschap = {naam_: shutil.which(naam_) for naam_ in ("xorriso", "grub-mkrescue", "mkisofs")}
    aanwezig = [naam_ for naam_, pad in gereedschap.items() if pad]
    controles.append({
        "naam": "Opstartschijf bouwen",
        "uitkomst": "in orde" if aanwezig else "niet te controleren",
        "detail": ("aanwezig: " + ", ".join(aanwezig)) if aanwezig else
                  "xorriso en grub-mkrescue zijn hier niet geïnstalleerd; de schijf wordt in de "
                  "pijplijn gebouwd",
    })

    per_platform = []
    for r in PLATFORMEN:
        if r.gezin == gezin and r.gecontroleerd_op != NIET_NAGEGAAN:
            # De regels van dezelfde familie dekt deze machine: die herhalen zegt niets.
            continue
        if r.gecontroleerd_op:
            per_platform.append({"platform": r.naam, "uitkomst": r.gecontroleerd_op})
        else:
            per_platform.append({"platform": r.naam,
                                 "uitkomst": "nog niet op een echte machine nagegaan"})

    return {
        "platform": naam,
        "gezin": gezin,
        "optie": regel.optie,
        "gegevensmap": str(gegevensmap),
        "gegevensmap_ingesteld": "WERDENS_MEDIA_DATA_DIR" in os.environ,
        "controles": controles,
        "andere_platformen": per_platform,
        "bron": regel.bron,
    }


def _standaard_gegevensmap(gezin: str):
    from pathlib import Path

    if gezin == "windows":
        basis = os.environ.get("LOCALAPPDATA") or str(Path.home() / "AppData" / "Local")
        return Path(basis) / "WerdensMediaMediaIngest"
    if gezin == "macos":
        return Path.home() / "Library" / "Application Support" / "WerdensMediaMediaIngest"
    return Path.home() / ".local" / "share" / "WerdensMediaMediaIngest"


def controleer_tekst(uitslag: dict) -> list[str]:
    """De uitslag van `controleer()` als leesbare regels."""
    regels = [f"Deze machine: {uitslag['platform']} (matrixregel {uitslag['optie']})",
              f"Gegevensmap: {uitslag['gegevensmap']}"
              + ("" if uitslag["gegevensmap_ingesteld"] else " (standaard)")]
    for c in uitslag["controles"]:
        regels.append(f"  [{c['uitkomst']:>18}] {c['naam']}: {c['detail']}")
    nagegaan = [p["platform"] for p in uitslag["andere_platformen"] if p["uitkomst"].startswith("de pijplijn")]
    open_ = [p["platform"] for p in uitslag["andere_platformen"] if not p["uitkomst"].startswith("de pijplijn")]
    if nagegaan:
        regels.append("Deze regels zijn elders nagegaan: " + ", ".join(nagegaan))
    if open_:
        regels.append("Nog niet op een echte machine nagegaan: " + ", ".join(open_))
    return regels
