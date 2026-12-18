#!/usr/bin/env python3
"""Haalt Debian-pakketten met alles waar ze van afhangen binnen en pakt ze uit, zonder root.

Dit gereedschap zet op een schijf een klein Linux-systeem neer (een bootbare appliance) zonder
``debootstrap`` en zonder root. Het leest de pakketindex van de Debian-spiegel, rekent de
afhankelijkheden uit (Depends en Pre-Depends), haalt de ``.deb``-bestanden op naar een cache en
pakt ze met ``dpkg-deb -x`` uit in de doelmap.

Draaien:

    python3 tools/fetch_debian_packages.py --doel <map> pakket [pakket ...]

Met ``--lijst`` laat het alleen zien wat er nodig is, zonder iets op te halen. Alles wat al
geïnstalleerd is wordt overgeslagen (die overschrijven we niet). Pakketten die niet in de index
staan -- meestal virtuele pakketten -- worden als "overgeslagen" gemeld.

Er wordt nooit iets buiten de doelmap of de cache geschreven. De bestandsnaam uit de index wordt
eerst gecontroleerd: hij moet met ``pool/`` beginnen en mag geen ``..`` bevatten.
"""
from __future__ import annotations

import argparse
import datetime
import lzma
import shutil
import subprocess
import sys
import urllib.error
import urllib.request
from pathlib import Path

#: De spiegel waar de pakketten en de index vandaan komen.
SPIEGEL = "https://deb.debian.org/debian"

#: De standaardwaarden voor suite, architectuur en de cachemap.
STANDAARD_SUITE = "trixie"
STANDAARD_ARCH = "amd64"
STANDAARD_CACHE = Path.home() / ".cache" / "werdens-debs"

#: Netwerktijdslimieten in seconden: ruim, maar niet eindeloos.
TIJDSLIMIET_INDEX = 120
TIJDSLIMIET_PAKKET = 300


class NetwerkFout(RuntimeError):
    """Het netwerk gaf geen antwoord, of een fout antwoord."""


class IndexFout(RuntimeError):
    """De pakketindex bevatte iets wat niet vertrouwd wordt."""


def _index_is_jong(stempel: Path, vandaag: datetime.date | None = None) -> bool:
    """Waar als de indexstempel van vandaag is (jonger dan een dag)."""
    if not stempel.is_file():
        return False
    try:
        datum = datetime.date.fromisoformat(stempel.read_text(encoding="utf-8").strip())
    except ValueError:
        return False
    vandaag = vandaag or datetime.date.today()
    return (vandaag - datum).days < 1


def lees_index(tekst: str) -> dict[str, dict[str, str]]:
    """Leest de tekst van een Packages-bestand en geeft per pakketnaam de velden terug.

    Regels die met een spatie beginnen horen bij het veld erboven (regelafbreking in de index) en
    worden er met een nieuwe regel aan vastgeplakt.
    """
    pakketten: dict[str, dict[str, str]] = {}
    for blok in tekst.split("\n\n"):
        if not blok.strip():
            continue
        velden: dict[str, str] = {}
        sleutel: str | None = None
        for regel in blok.split("\n"):
            if regel[:1] == " " and sleutel is not None:
                velden[sleutel] += "\n" + regel.strip()
            elif ":" in regel:
                sleutel, _, waarde = regel.partition(":")
                sleutel = sleutel.strip()
                velden[sleutel] = waarde.strip()
            else:
                sleutel = None
        if velden.get("Package"):
            pakketten[velden["Package"]] = velden
    return pakketten


def lees_index_pad(pad: Path) -> dict[str, dict[str, str]]:
    """Leest een met xz gecomprimeerd Packages-bestand van schijf."""
    with lzma.open(pad, "rt", encoding="utf-8", errors="replace") as bestand:
        return lees_index(bestand.read())


def _namen(veld: str) -> list[str]:
    """De pakketnamen uit een Depends- of Pre-Depends-veld.

    Per eis wordt het eerste alternatief genomen; versie-eisen (``(>= 1.2)``), architectuur-eisen
    (``[amd64]``) en ``${...}``-varianten gaan eraf. Die varianten zijn placeholders die de
    pakketbouwer invult en zeggen hier niets.
    """
    uit: list[str] = []
    for deel in (veld or "").split(","):
        deel = deel.split("|")[0].strip()  # eerste alternatief
        deel = deel.split("(")[0].strip()  # versie-eis eraf
        deel = deel.split("[")[0].strip()  # architectuur-eis eraf
        if not deel or deel.startswith("${"):
            continue
        uit.append(deel)
    return uit


def sluiting(
    index: dict[str, dict[str, str]], zaden: tuple[str, ...]
) -> tuple[list[str], list[str]]:
    """Alle pakketten die nodig zijn, in de volgorde waarin ze nodig zijn.

    Geeft twee lijsten terug: de pakketten die in de index staan (nodig) en de namen die er niet in
    staan (overgeslagen; dat zijn meestal virtuele pakketten). Een kringloop -- a hangt van b af en
    b van a -- loopt niet eindeloos door, want elk pakket wordt maar één keer bekeken.
    """
    nodig: list[str] = []
    overgeslagen: list[str] = []
    gezien: set[str] = set()
    te_doen: list[str] = list(zaden)
    while te_doen:
        naam = te_doen.pop(0)
        if naam in gezien:
            continue
        gezien.add(naam)
        if naam not in index:
            overgeslagen.append(naam)
            continue
        nodig.append(naam)
        velden = index[naam]
        te_doen.extend(_namen(velden.get("Depends", "")))
        te_doen.extend(_namen(velden.get("Pre-Depends", "")))
    return nodig, overgeslagen


def splits_nodig(
    index: dict[str, dict[str, str]],
    namen: list[str],
    is_geinstalleerd_fn,
) -> tuple[list[str], list[str]]:
    """Splitst de nodige pakketten in (nog te halen, al geïnstalleerd).

    ``is_geinstalleerd_fn`` wordt per naam aangeroepen en mag vervangen worden, zodat de aanroeper
    (of een test) zelf bepaalt wat "geïnstalleerd" betekent.
    """
    te_halen: list[str] = []
    uitgesloten: list[str] = []
    for naam in namen:
        if is_geinstalleerd_fn(naam):
            uitgesloten.append(naam)
        else:
            te_halen.append(naam)
    return te_halen, uitgesloten


def is_geinstalleerd(naam: str) -> bool:
    """Waar als het pakket volgens dpkg-query al geïnstalleerd is.

    Ontbreekt dpkg-query (geen Debian-achtige machine), dan wordt niets overgeslagen.
    """
    if shutil.which("dpkg-query") is None:
        return False
    try:
        uit = subprocess.run(
            ["dpkg-query", "-W", "-f=${Status}", naam],
            capture_output=True,
            text=True,
            timeout=30,
        )
    except (OSError, subprocess.SubprocessError):
        return False
    return "install ok installed" in uit.stdout


def controleer_bestandsnaam(bestandsnaam: str) -> str:
    """Controleert de bestandsnaam uit de index voordat er iets mee gebeurt.

    De naam moet met ``pool/`` beginnen en mag geen ``..`` bevatten. Zo kan een kwaadaardige of
    kapotte index niets buiten de cachemap laten belanden.
    """
    naam = (bestandsnaam or "").strip()
    if not naam:
        raise IndexFout("de index gaf een lege bestandsnaam")
    if not naam.startswith("pool/"):
        raise IndexFout(
            f"onveilige bestandsnaam uit de index (begint niet met 'pool/'): {naam!r}"
        )
    if ".." in naam:
        raise IndexFout(f"onveilige bestandsnaam uit de index (bevat '..'): {naam!r}")
    if naam.startswith("/") or "\\" in naam:
        raise IndexFout(f"onveilige bestandsnaam uit de index (absoluut pad): {naam!r}")
    return naam


def haal_index(
    cache: Path,
    suite: str,
    arch: str,
    ververs: bool = False,
    stil: bool = False,
) -> dict[str, dict[str, str]]:
    """Leest de pakketindex, uit de cache of van de spiegel.

    De index wordt in de cache bewaard met de datum erbij en opnieuw gebruikt als hij jonger is
    dan een dag, tenzij ``ververs`` waar is.
    """
    cache.mkdir(parents=True, exist_ok=True)
    bestand = cache / f"Packages_{suite}_{arch}.xz"
    stempel = cache / f"Packages_{suite}_{arch}.datum"
    if not ververs and bestand.is_file() and _index_is_jong(stempel):
        if not stil:
            print(f"index uit cache: {bestand}")
    else:
        url = f"{SPIEGEL}/dists/{suite}/main/binary-{arch}/Packages.xz"
        if not stil:
            print(f"index ophalen: {url}")
        try:
            with urllib.request.urlopen(url, timeout=TIJDSLIMIET_INDEX) as antwoord:
                gegevens = antwoord.read()
        except (urllib.error.URLError, OSError) as fout:
            raise NetwerkFout(f"kon de pakketindex niet ophalen van {url}: {fout}") from fout
        bestand.write_bytes(gegevens)
        stempel.write_text(datetime.date.today().isoformat(), encoding="utf-8")
    return lees_index_pad(bestand)


def haal_pakket(
    index: dict[str, dict[str, str]],
    naam: str,
    cache: Path,
    stil: bool = False,
) -> Path:
    """Haalt één .deb op naar de cache (niet opnieuw als hij er al staat)."""
    velden = index[naam]
    bestandsnaam = controleer_bestandsnaam(velden.get("Filename", ""))
    lokaal = cache / Path(bestandsnaam).name
    if lokaal.is_file():
        if not stil:
            print(f"  uit cache: {naam}")
        return lokaal
    url = f"{SPIEGEL}/{bestandsnaam}"
    if not stil:
        print(f"  ophalen: {naam} ({url})")
    try:
        with urllib.request.urlopen(url, timeout=TIJDSLIMIET_PAKKET) as antwoord:
            gegevens = antwoord.read()
    except (urllib.error.URLError, OSError) as fout:
        raise NetwerkFout(f"kon {url} niet ophalen: {fout}") from fout
    lokaal.write_bytes(gegevens)
    return lokaal


def pak_uit(deb: Path, doel: Path) -> tuple[int, str]:
    """Pakt een .deb uit in de doelmap met dpkg-deb -x. Geeft (terugcode, foutmelding)."""
    doel.mkdir(parents=True, exist_ok=True)
    uit = subprocess.run(
        ["dpkg-deb", "-x", str(deb), str(doel)],
        capture_output=True,
        text=True,
    )
    return uit.returncode, uit.stderr


def haal_en_pak_uit(
    index: dict[str, dict[str, str]],
    namen: list[str],
    cache: Path,
    doel: Path,
    stil: bool = False,
) -> tuple[int, int]:
    """Haalt elk pakket op en pakt het uit. Geeft (opgehaald, mislukt) terug."""
    opgehaald = 0
    mislukt = 0
    for naam in namen:
        try:
            deb = haal_pakket(index, naam, cache, stil=stil)
        except (NetwerkFout, IndexFout) as fout:
            print(f"MISLUKT {naam}: {fout}", file=sys.stderr)
            mislukt += 1
            continue
        code, foutmelding = pak_uit(deb, doel)
        if code != 0:
            print(
                f"MISLUKT {naam}: uitpakken mislukte: {foutmelding.strip()[:200]}",
                file=sys.stderr,
            )
            mislukt += 1
            continue
        opgehaald += 1
        if not stil:
            print(f"  uitgepakt: {naam}")
    return opgehaald, mislukt


def _lees_argumenten(argv: list[str] | None) -> argparse.Namespace:
    """Leest de opdrachtregel."""
    ontleder = argparse.ArgumentParser(
        description=(
            "Haalt Debian-pakketten met hun afhankelijkheden binnen en pakt ze uit, zonder root."
        )
    )
    ontleder.add_argument("--doel", required=True, help="de map waarin de pakketten uitgepakt worden")
    ontleder.add_argument("pakketten", nargs="+", help="de pakketten die nodig zijn")
    ontleder.add_argument("--suite", default=STANDAARD_SUITE, help="de Debian-suite (standaard trixie)")
    ontleder.add_argument("--arch", default=STANDAARD_ARCH, help="de architectuur (standaard amd64)")
    ontleder.add_argument(
        "--cache",
        default=str(STANDAARD_CACHE),
        help="waar de pakketten en de index blijven staan (standaard ~/.cache/werdens-debs)",
    )
    ontleder.add_argument(
        "--lijst",
        action="store_true",
        help="alleen laten zien wat er nodig is, niets ophalen",
    )
    ontleder.add_argument("--ververs", action="store_true", help="de index opnieuw ophalen")
    ontleder.add_argument(
        "--alles",
        action="store_true",
        help=(
            "ook pakketten meenemen die op deze machine al geïnstalleerd zijn; nodig bij het "
            "bouwen van een schijf, want wat hier staat, staat daar nog niet"
        ),
    )
    ontleder.add_argument("--stil", action="store_true", help="minder uitvoer")
    return ontleder.parse_args(argv)


def kies_overslaan_functie(alles: bool):
    """Welke pakketten mogen worden overgeslagen?

    Standaard slaan we over wat op deze machine al geïnstalleerd is. Bij het bouwen van een schijf
    is dat juist verkeerd: het systeem op de schijf is leeg, dus alles moet mee. Met ``alles``
    wordt er dus niets overgeslagen.
    """
    if alles:
        return lambda _naam: False
    return is_geinstalleerd


def main(argv: list[str] | None = None) -> int:
    """Het hele gereedschap. Geeft 0 bij succes, 1 als er iets misging."""
    argumenten = _lees_argumenten(argv)
    cache = Path(argumenten.cache).expanduser()
    doel = Path(argumenten.doel).expanduser()

    try:
        index = haal_index(
            cache,
            argumenten.suite,
            argumenten.arch,
            ververs=argumenten.ververs,
            stil=argumenten.stil,
        )
    except NetwerkFout as fout:
        print(f"fout: {fout}", file=sys.stderr)
        return 1

    nodig, overgeslagen = sluiting(index, tuple(argumenten.pakketten))

    if argumenten.lijst:
        for naam in nodig:
            print(naam)
        for naam in overgeslagen:
            print(f"overgeslagen (niet in de index): {naam}")
        print(
            f"nodig: {len(nodig)}, opgehaald: 0, uitgesloten: 0, "
            f"overgeslagen: {len(overgeslagen)}, mislukt: 0"
        )
        return 0

    if shutil.which("dpkg-query") is None and not argumenten.stil and not argumenten.alles:
        print("dpkg-query ontbreekt: er wordt niets overgeslagen op basis van installatie.")

    te_halen, uitgesloten = splits_nodig(
        index, nodig, kies_overslaan_functie(argumenten.alles)
    )
    for naam in uitgesloten:
        if not argumenten.stil:
            print(f"  al geïnstalleerd, overslaan: {naam}")

    opgehaald, mislukt = haal_en_pak_uit(
        index, te_halen, cache, doel, stil=argumenten.stil
    )

    print(
        f"nodig: {len(nodig)}, opgehaald: {opgehaald}, uitgesloten: {len(uitgesloten)}, "
        f"overgeslagen: {len(overgeslagen)}, mislukt: {mislukt}"
    )
    return 1 if mislukt else 0


if __name__ == "__main__":
    raise SystemExit(main())
