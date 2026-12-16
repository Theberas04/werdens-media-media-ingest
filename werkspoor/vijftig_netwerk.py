"""Netwerk en cloud: groep C van het 50-boek (opties 18-24).

Dit is de eerste laag bovenop `cloud.py`, `cloud_synchronisatie.py` en `vensters.py`.
Waar die modules weten *wat* een dienst is, hoe de ondertekening van een S3-verzoek in
elkaar zit en binnen welke uren een venster loopt, gaat deze module over wat er bij een
echte inname gebeurt zodra het materiaal de machine verlaat:

* **18 Extra clouddoelen** — naast OneDrive SharePoint, Google Drive, Dropbox, Box of
  S3-compatibele opslag als bestemming kiezen, met per dienst waar je op moet letten.
* **19 Uploadvenster** — uploads alleen binnen de ingestelde uren, zodat ze niet met het
  gewone netwerkverkeer botsen; de wachtrij wordt in "nu" en "straks" gesplitst.
* **20 Versleutelde upload** — per productie een wachtwoord dat de bestanden in de cloud
  beveiligt, met een terugweg die controleert of het wachtwoord klopte.
* **22 Uploadbewijs per bestand** — een logboek met tijd, doelpad en controlesom per
  bestand, dat zich als bewijs laat uitvoeren.
* **24 Netwerkshare als bestemming** — direct naar de redactieserver kopiëren, als
  alternatief voor of naast de cloud, met een controlesom per bestand.

De module leent bewust wat er al is: de dienstentabel en de S3-bestemming komen uit
`cloud.py`, het stroomcijfer en de sleutelafdruk uit `cloud_synchronisatie.py`, en het
tijdvenster uit `vensters.py`. Wat hier nieuw is, is het samenbrengen: de keuzelijst, de
planning, de versleutelde map met zijn manifest, het bewijslogboek en de echte kopie.

Er wordt niets naar buiten verstuurd. Alle bestanden worden alleen geschreven in de mappen
die de aanroeper zelf opgeeft; een functie die een map nodig heeft weigert netjes als die
map er niet is, in plaats van ergens anders te schrijven.
"""
from __future__ import annotations

import csv
import hashlib
import json
from datetime import datetime
from pathlib import Path

from doorgifte import cloud
from doorgifte import cloud_synchronisatie
from applicatie import vensters
#: Het standaard uploadvenster van optie 19: van 19:00 tot 07:00, elke dag. Groot genoeg
#: om de hele avond en nacht te benutten en over middernacht heen te lopen.
STANDAARD_UPLOADVENSTER = ("19:00", "07:00")

#: Hoe een versleuteld bestand heet: de oorspronkelijke naam met deze uitgang erachter.
VERSLEUTELD_UITGANG = ".enc"

#: De naam van het klein bestand dat bij een versleutelde map hoort: de sleutelafdruk en
#: per bestand de controlewaarde van het origineel, zodat het terugdraaien te controleren is.
VERSLEUTELING_MANIFEST = "versleuteling.json"

#: De uitgang van het versleutelingsmanifest zelf, zodat het niet als media telt.
MEDIA_UITGANGEN = (VERSLEUTELD_UITGANG,)


# --------------------------------------------------------------------------
# 18: extra clouddoelen naast OneDrive
# --------------------------------------------------------------------------

def extra_clouddoelen(*, diensten: tuple = cloud.DIENSTEN) -> list[dict]:
    """18 — Welke clouddoelen zijn er naast OneDrive?

    Neemt de dienstentabel van `cloud.py` en laat alleen Microsoft OneDrive weg: dat is de
    bestemming die de software al gebruikt. Elke regel noemt de naam, hoe je er komt
    (een synchronisatiemap, een netwerkshare of een S3-koppelvlak) en het eerste punt om op
    te letten. Zo is "welke cloud kunnen we nog meer gebruiken" een lijst en geen zoekwerk.
    """
    uit = []
    for regel in diensten:
        if regel.naam == "Microsoft OneDrive":
            continue
        uit.append({
            "naam": regel.naam,
            "transport": regel.transport,
            "transport_label": cloud.TRANSPORT_LABELS[regel.transport],
            "koppelvlak": regel.koppelvlak,
            "mapnaam": regel.mapnaam,
            "eerste_punt": regel.advies[0] if regel.advies else regel.omschrijving,
            "bron": regel.bron,
        })
    return uit


def clouddoel(naam: str) -> dict:
    """18 — Zoek één clouddoel op en zeg hoe de software er komt.

    Leunt op `cloud.dienst` voor het opzoeken (inclusief een voorstel als de naam net niet
    klopt) en vertaalt dat naar één regel met het koppelvlak erbij: ``map``, ``s3`` of
    ``nog niet``. Zo weet je vóór je begint of een bestemming werkt of alleen met de hand.
    """
    soort = cloud.dienst(naam)
    return {
        "naam": soort.naam,
        "transport": soort.transport,
        "transport_label": cloud.TRANSPORT_LABELS[soort.transport],
        "koppelvlak": soort.koppelvlak,
        "mapnaam": soort.mapnaam,
        "advies": list(soort.advies),
        "bron": soort.bron,
    }


def maak_s3_doel(naam: str, emmer: str, sleutel_id: str, geheim: str, *,
                 voorvoegsel: str = "") -> dict:
    """18 — Bouw een S3-bestemming met het eindpunt van de aanbieder erin.

    Dit is niets meer dan `cloud_synchronisatie.maak_s3_bestemming` die de voorinstelling
    invult, zodat Wasabi, Backblaze en MinIO niet per machine verschillen. Er wordt niets
    verstuurd: het resultaat beschrijft alleen naar welke emmer en welk eindpunt het zou
    gaan, zodat je dat op het scherm kunt laten zien voordat je op verzenden drukt.
    """
    bestemming = cloud_synchronisatie.maak_s3_bestemming(
        naam, emmer, sleutel_id, geheim, voorvoegsel=voorvoegsel)
    return {
        "aanbieder": naam,
        "eindpunt": bestemming.eindpunt,
        "emmer": bestemming.emmer,
        "regio": bestemming.regio,
        "voorvoegsel": bestemming.voorvoegsel,
        "koppelvlak": "s3",
    }


# --------------------------------------------------------------------------
# 19: uploadvenster
# --------------------------------------------------------------------------

def uploadvenster(moment: datetime, *, van: str = STANDAARD_UPLOADVENSTER[0],
                  tot: str = STANDAARD_UPLOADVENSTER[1],
                  dagen: tuple[int, ...] | None = None) -> dict:
    """19 — Mag er nu geüpload worden, en zo niet: wanneer weer wel?

    Het venster loopt standaard van 19:00 tot 07:00 en mag over middernacht heen, zodat de
    hele avond en nacht meetellen. Buiten het venster blijft de wachtrij staan; het antwoord
    zegt ook hoe laat het weer opengaat. Het tijdrekenen zelf gebeurt door `vensters.py`.
    """
    venster = vensters.Venster(
        "uploadvenster", van, tot, tuple(dagen) if dagen is not None else (0, 1, 2, 3, 4, 5, 6))
    binnen = venster.bevat(moment)
    volgend = None if binnen else vensters.eerstvolgend_moment(venster, moment)
    return {
        "moment": moment.isoformat(timespec="minutes"),
        "venster": venster.beschrijf(),
        "binnen_venster": binnen,
        "volgend_moment": volgend.isoformat(timespec="minutes") if volgend else None,
        "tekst": ("Binnen het uploadvenster: uploads mogen nu lopen." if binnen else
                  ("Buiten het uploadvenster; de uploads wachten tot "
                   f"{volgend.isoformat(timespec='minutes')}." if volgend else
                   "Buiten het uploadvenster en het gaat binnen de grens niet meer open.")),
    }


def plan_uploadvenster(taken, moment: datetime, **venster_opties) -> dict:
    """19 — Splits de wachtrij in wat nu mag en wat tot het venster wacht.

    `taken` zijn de wachtrijtaken (zoals `onedrive.UploadQueue` ze aanlevert); er wordt
    niets aan de taken zelf veranderd. De volgorde binnen beide helften blijft gelijk.
    """
    stand = uploadvenster(moment, **venster_opties)
    nu = list(taken) if stand["binnen_venster"] else []
    wacht = [] if stand["binnen_venster"] else list(taken)
    return {
        "binnen_venster": stand["binnen_venster"],
        "nu": nu,
        "wacht": wacht,
        "volgend_moment": stand["volgend_moment"],
        "tekst": (f"{len(nu)} taak/taken mogen nu, {len(wacht)} wacht(en) op het venster."),
    }


# --------------------------------------------------------------------------
# 20: versleutelde upload
# --------------------------------------------------------------------------

def versleutelde_upload(bron_map, doel_map, wachtwoord: str, *,
                        uitgang: str = VERSLEUTELD_UITGANG) -> dict:
    """20 — Versleutel een productiemap met het wachtwoord van die productie.

    Elk bestand wordt met het meegegeven wachtwoord versleuteld weggeschreven in `doel_map`
    (met ``uitgang`` erachter); de bron blijft ongemoeid. Naast de versleutelde bestanden
    komt er een klein manifest met de sleutelafdruk en per bestand de controlewaarde van het
    origineel, zodat `ontsleutel_upload` later kan bewijzen dat het juiste wachtwoord is
    gebruikt. Er wordt alleen in `doel_map` geschreven.
    """
    bron = Path(bron_map)
    if not bron.is_dir():
        raise cloud_synchronisatie.SyncError(
            f"{bron} bestaat niet; er valt niets te versleutelen.")
    if not str(wachtwoord).strip():
        raise cloud_synchronisatie.SyncError("Zonder wachtwoord wordt er niets versleuteld.")
    doel = Path(doel_map)
    doel.mkdir(parents=True, exist_ok=True)

    bestanden = []
    for pad in sorted(p for p in bron.rglob("*") if p.is_file()):
        ruw = pad.read_bytes()
        versleuteld = cloud_synchronisatie.versleutel(ruw, wachtwoord)
        rel = pad.relative_to(bron).as_posix()
        uit = doel / (rel + uitgang)
        uit.parent.mkdir(parents=True, exist_ok=True)
        uit.write_bytes(versleuteld)
        bestanden.append({
            "bestand": rel,
            "versleuteld": rel + uitgang,
            "bytes": len(versleuteld),
            "sha256_bron": hashlib.sha256(ruw).hexdigest(),
            "sha256_versleuteld": hashlib.sha256(versleuteld).hexdigest(),
        })

    manifest = {
        "productie": bron.name,
        "uitgang": uitgang,
        "sleutelafdruk": cloud_synchronisatie.sleutelafdruk(wachtwoord),
        "bestanden": bestanden,
    }
    (doel / VERSLEUTELING_MANIFEST).write_text(
        json.dumps(manifest, ensure_ascii=False, indent=2), encoding="utf-8")
    return {
        **manifest,
        "aantal": len(bestanden),
        "tekst": (f"{len(bestanden)} bestand(en) versleuteld; geef het wachtwoord apart aan "
                  f"de klant (afdruk {manifest['sleutelafdruk'][:12]}…)."),
    }


def ontsleutel_upload(versleutelde_map, doel_map, wachtwoord: str, *,
                      uitgang: str = VERSLEUTELD_UITGANG) -> dict:
    """20 — Draai de versleuteling terug en controleer of het wachtwoord klopte.

    Leest het manifest dat bij de versleuteling is geschreven en vergelijkt de uitkomst per
    bestand met de controlewaarde van het origineel. Klopt het wachtwoord niet, dan komt er
    niets in `doel_map` te staan en meldt de uitkomst dat met zoveel woorden: er wordt niet
    stil met onbruikbare bestanden doorgewerkt.
    """
    bron = Path(versleutelde_map)
    manifest_pad = bron / VERSLEUTELING_MANIFEST
    if not manifest_pad.is_file():
        raise cloud_synchronisatie.SyncError(
            f"Geen {VERSLEUTELING_MANIFEST} in {bron}; deze map is niet door de software "
            "versleuteld.")
    manifest = json.loads(manifest_pad.read_text(encoding="utf-8"))
    doel = Path(doel_map)
    doel.mkdir(parents=True, exist_ok=True)

    hersteld, mislukt = [], []
    for regel in manifest.get("bestanden", []):
        versleuteld_pad = bron / regel["versleuteld"]
        ruw = cloud_synchronisatie.ontsleutel(versleuteld_pad.read_bytes(), wachtwoord)
        if hashlib.sha256(ruw).hexdigest() != regel["sha256_bron"]:
            mislukt.append(regel["bestand"])
            continue
        uit = doel / regel["bestand"]
        uit.parent.mkdir(parents=True, exist_ok=True)
        uit.write_bytes(ruw)
        hersteld.append(regel["bestand"])

    juist = not mislukt
    return {
        "hersteld": hersteld,
        "mislukt": mislukt,
        "aantal": len(hersteld),
        "wachtwoord_klopt": juist,
        "tekst": (f"{len(hersteld)} bestand(en) teruggezet." if juist else
                  "Het wachtwoord klopt niet: er is niets teruggezet."),
    }


# --------------------------------------------------------------------------
# 22: uploadbewijs per bestand
# --------------------------------------------------------------------------

def _voeg_regel_toe(pad: Path, regel: dict) -> None:
    """Schrijf één JSON-regel bij, ook als het bestand op een half record eindigt.

    Eindigt het bestand niet op een nieuwe regel (bijvoorbeeld omdat een vorige schrijfactie
    werd afgebroken), dan komt die er eerst neer; anders plakt het nieuwe record aan het halve
    vast en gaan ze allebei verloren.
    """
    pad.parent.mkdir(parents=True, exist_ok=True)
    if pad.is_file():
        with pad.open("rb") as inp:
            inp.seek(0, 2)
            if inp.tell():
                inp.seek(-1, 2)
                if inp.read(1) != b"\n":
                    with pad.open("a", encoding="utf-8") as uit:
                        uit.write("\n")
    with pad.open("a", encoding="utf-8") as uit:
        uit.write(json.dumps(regel, ensure_ascii=False) + "\n")


class UploadbewijsPerBestand:
    """22 — Een logboek met tijd, doelpad en controlesom per bestand.

    Elke geüploade upload krijgt één regel met de tijd, de naam van het bestand, het doelpad
    in de cloud, de controlesom en naar welke dienst het ging. Regels worden als JSON-regels
    bijgeschreven, dus een half geschreven regel kan de rest niet onleesbaar maken. Met
    `exporteer` gaat het geheel als spreadsheet de deur uit en met `controleer` wordt het
    bewijs naast de werkelijke bestanden gelegd.
    """

    def __init__(self, pad: str | Path):
        self.pad = Path(pad)

    def noteer(self, *, bestand: str, doel: str, sha256: str = "", bytes_: int = 0,
               dienst: str = "", nu: datetime | None = None) -> dict:
        """Zet één bestand in het bewijs met het moment erbij."""
        moment = (nu or datetime.now()).isoformat(timespec="seconds")
        regel = {"tijd": moment, "bestand": str(bestand), "doel": str(doel),
                 "sha256": str(sha256), "bytes": int(bytes_), "dienst": str(dienst)}
        _voeg_regel_toe(self.pad, regel)
        return regel

    def regels(self) -> list[dict]:
        """Alle bewijsregels, oudste eerst; een half geschreven regel wordt overgeslagen."""
        if not self.pad.is_file():
            return []
        uit = []
        for regel in self.pad.read_text(encoding="utf-8").splitlines():
            if not regel.strip():
                continue
            try:
                uit.append(json.loads(regel))
            except json.JSONDecodeError:
                continue
        return uit

    def exporteer(self, pad: str | Path) -> dict:
        """22 — Schrijf het bewijs als spreadsheet, om aan de klant te geven."""
        bestemming = Path(pad)
        bestemming.parent.mkdir(parents=True, exist_ok=True)
        regels = self.regels()
        with bestemming.open("w", encoding="utf-8", newline="") as uit:
            schrijver = csv.writer(uit)
            schrijver.writerow(["tijd", "bestand", "doel", "sha256", "bytes", "dienst"])
            for regel in regels:
                schrijver.writerow([regel.get("tijd", ""), regel.get("bestand", ""),
                                    regel.get("doel", ""), regel.get("sha256", ""),
                                    regel.get("bytes", 0), regel.get("dienst", "")])
        return {"pad": str(bestemming), "regels": len(regels),
                "tekst": f"{len(regels)} bewijsregel(s) weggeschreven naar {bestemming}."}

    def controleer(self, aanwezig: dict[str, str]) -> dict:
        """22 — Klopt het bewijs nog met wat er in de cloud staat?

        `aanwezig` is een tabel doelpad → controlesom zoals de cloud die nu meldt. Wat
        afwijkt of ontbreekt wordt apart gezet; er wordt niets stil goedgekeurd.
        """
        goed, afwijkend, ontbrekend = [], [], []
        for regel in self.regels():
            doel = str(regel.get("doel", ""))
            if doel not in aanwezig:
                ontbrekend.append(doel)
            elif str(aanwezig[doel]).casefold() != str(regel.get("sha256", "")).casefold():
                afwijkend.append(doel)
            else:
                goed.append(doel)
        return {"goed": goed, "afwijkend": afwijkend, "ontbrekend": ontbrekend,
                "tekst": (f"{len(goed)} in orde, {len(afwijkend)} afwijkend, "
                          f"{len(ontbrekend)} ontbrekend.")}


# --------------------------------------------------------------------------
# 24: netwerkshare als bestemming
# --------------------------------------------------------------------------

def netwerkshare_bestemming(pad, *, dienst_naam: str = "NAS via SMB") -> dict:
    """24 — Kan er echt naar de redactieserver geschreven worden?

    Dit is de controle vooraf: `cloud.controleer_map` kijkt of de map bestaat, of er
    geschreven kan worden en of er een spoor van een netwerkshare te vinden is. Er wordt niet
    "in orde" gezegd zonder bewijs — een map die leesbaar is maar dicht zit wordt gemeld.
    """
    uitslag = cloud.controleer_map(pad, dienst_naam=dienst_naam)
    uitslag["tekst"] = (
        f"{uitslag['pad']} is beschrijfbaar." if uitslag["schrijfbaar"] else
        f"{uitslag['pad']} is niet beschrijfbaar of niet bereikbaar.")
    return uitslag


def kopieer_naar_share(bron_paden, share_map, *, overschrijf: bool = False) -> dict:
    """24 — Kopieer echt naar de redactieserver, met een controlesom per bestand.

    `bron_paden` zijn de bestanden op de SSD; `share_map` is de map op de server en moet al
    bestaan — er wordt niets buiten die map geschreven. Elk bestand wordt gekopieerd en de
    controlesom van het origineel wordt na het schrijven nog één keer met de kopie vergeleken
    (terugleescontrole). Staat een bestand er al, dan wordt het overgeslagen tenzij
    `overschrijf` aan staat; een afwijkende of mislukte kopie wordt apart gemeld.
    """
    share = Path(share_map)
    if not share.is_dir():
        raise NotADirectoryError(
            f"{share} bestaat niet; er wordt niets buiten een bestaande share geschreven.")

    gekopieerd, overgeslagen, mislukt = [], [], []
    for bron in bron_paden:
        bron = Path(bron)
        if not bron.is_file():
            mislukt.append({"bestand": str(bron), "reden": "geen bestand"})
            continue
        doel = share / bron.name
        if doel.exists() and not overschrijf:
            overgeslagen.append(bron.name)
            continue
        ruw = bron.read_bytes()
        bron_controle = hashlib.sha256(ruw).hexdigest()
        doel.write_bytes(ruw)
        doel_controle = hashlib.sha256(doel.read_bytes()).hexdigest()
        if doel_controle != bron_controle:
            mislukt.append({"bestand": bron.name, "reden": "controlesom wijkt af"})
            continue
        gekopieerd.append({"bestand": bron.name, "bytes": len(ruw),
                           "sha256": bron_controle, "doel": str(doel)})

    return {
        "share": str(share),
        "gekopieerd": gekopieerd,
        "overgeslagen": overgeslagen,
        "mislukt": mislukt,
        "aantal": len(gekopieerd),
        "tekst": (f"{len(gekopieerd)} bestand(en) naar {share} gekopieerd en gecontroleerd; "
                  f"{len(overgeslagen)} overgeslagen, {len(mislukt)} mislukt."),
    }


# --------------------------------------------------------------------------
# De optielijst en de beschrijving
# --------------------------------------------------------------------------

#: (nummer, titel, functienaam) van groep C — Netwerk en cloud.
OPTIES = (
    (18, "Extra clouddoelen", "extra_clouddoelen"),
    (19, "Uploadvenster", "uploadvenster"),
    (20, "Versleutelde upload", "versleutelde_upload"),
    (22, "Uploadbewijs per bestand", "UploadbewijsPerBestand"),
    (24, "Netwerkshare als bestemming", "kopieer_naar_share"),
)


def beschrijf() -> str:
    """Een leesbare tabel van groep C voor op de opdrachtregel."""
    regels = ["Netwerk en cloud (50-boek groep C, opties 18-24)", "",
              f"{'NR':<4}{'FUNCTIE':<26}TITEL"]
    for nummer, titel, functie in OPTIES:
        regels.append(f"{nummer:<4}{functie:<26}{titel}")
    regels.append("")
    regels.append(f"Uploadvenster standaard: {STANDAARD_UPLOADVENSTER[0]} tot "
                  f"{STANDAARD_UPLOADVENSTER[1]} (loopt over middernacht)")
    return "\n".join(regels)
