"""Cloudplatformen en synchronisatie: groep E van het 250-boek (opties 70-86).

Dit is de laag bovenop `cloud.py`. Waar `cloud.py` weet *wat* een dienst is en hoe
de ondertekening van een S3-verzoek in elkaar zit, gaat deze module over het
dagelijkse werk: *welke* diensten je naast OneDrive kunt gebruiken, hoe je de map
op de SSD één op één in de cloud terugzet, in welke volgorde je uploadt, wanneer
iets pas de deur uit mag, en wat er met de cloudopslag gebeurt als die vol loopt.

Er wordt niets naar buiten verstuurd. Alles wat hier staat is boekhouding, ordening
en meten op bestanden en op de takenlijst die de wachtrij van `onedrive` aanlevert.
De taken worden daarom als gewone woordenboeken aangenomen (met `shoot`, `card_id`,
`status`, `bytes`, `completed_utc`), zodat deze module niet vastzit aan één wachtrij
en zonder netwerk te toetsen valt.

Twee dingen die de module bewust niet doet: een sleutel of wachtwoord verzinnen waar
de klant geen zeggenschap over heeft, en "in orde" zeggen zonder bewijs. Versleutelen
gebeurt met een sleutel die je zelf meegeeft; de afdruk van die sleutel hoort bij de
klant, niet bij de software.
"""
from __future__ import annotations

import hashlib
import re
from datetime import datetime
from pathlib import Path

from doorgifte import cloud
#: De diensten van Microsoft die de software al gebruikt; de rest is "extra".
MICROSOFT = ("Microsoft OneDrive", "SharePoint", "Microsoft Teams")

#: S3-compatibele aanbieders met hun eindpunt en standaardregio. De eindpunten zijn
#: de openbare adressen die de aanbieder zelf noemt; het is een beginpunt, niet meer.
S3_VOORINSTELLINGEN = {
    "Wasabi": {"eindpunt": "https://s3.eu-central-1.wasabisys.com", "regio": "eu-central-1"},
    "Backblaze B2": {"eindpunt": "https://s3.eu-central-003.backblazeb2.com", "regio": "eu-central-003"},
    "MinIO": {"eindpunt": "https://minio.local:9000", "regio": "us-east-1"},
    "Amazon S3": {"eindpunt": "https://s3.eu-west-1.amazonaws.com", "regio": "eu-west-1"},
    "Google Cloud Storage": {"eindpunt": "https://storage.googleapis.com", "regio": "auto"},
}

#: Van groot naar klein: hoe klein mag een upload zijn voordat het "een klein bestand" heet?
KLEIN_GRENS = 100 * 1024 * 1024

#: Standaarddrempel (deel van de limiet) waarboven de opslag "bijna vol" heet.
OPSLAG_DREMPEL = 0.9


class SyncError(ValueError):
    """Een opdracht die niet uit te voeren is, met uitleg."""


# ---------------------------------------------------------------------------
# 70-71: welke platformen, en hoe richt je er een eigen in
# ---------------------------------------------------------------------------

def extra_synchronisatiediensten(*, diensten: tuple = cloud.DIENSTEN) -> list[dict]:
    """70 — Welke synchronisatiediensten zijn er naast OneDrive en SharePoint?

    Neemt de diensten uit `cloud.py` die met een synchronisatiemap werken en
    laat de Microsoft-diensten eruit: dat is de keuzelijst die een klant te zien
    krijgt als hij Dropbox of Box vraagt. Per dienst staat erbij hoe de map heet
    en waar je op moet letten.
    """
    uit = []
    for regel in diensten:
        if regel.transport != cloud.SYNC or regel.naam in MICROSOFT:
            continue
        uit.append({"naam": regel.naam, "mapnaam": regel.mapnaam,
                    "eerste_punt": regel.advies[0] if regel.advies else regel.omschrijving,
                    "bron": regel.bron})
    return uit


def s3_voorinstellingen(*, naam: str = "") -> object:
    """71 — De eindpunten en regio's van Wasabi, Backblaze en MinIO.

    Zonder `naam` krijg je de hele tabel; met `naam` alleen die van één aanbieder.
    Zo hoef je het eindpunt niet te onthouden en vul je alleen emmer, sleutel-id
    en geheim in.
    """
    if not naam:
        return {k: dict(v) for k, v in S3_VOORINSTELLINGEN.items()}
    kaal = naam.strip().casefold()
    for sleutel, waarde in S3_VOORINSTELLINGEN.items():
        if sleutel.casefold() == kaal or kaal in sleutel.casefold():
            return {"naam": sleutel, **waarde}
    raise SyncError(f"Onbekende S3-aanbieder '{naam}'. Kies uit: "
                    + ", ".join(S3_VOORINSTELLINGEN))


def maak_s3_bestemming(naam: str, emmer: str, sleutel_id: str, geheim: str, *,
                       voorvoegsel: str = "") -> "cloud.S3Bestemming":
    """71 — Bouw een S3-bestemming met het eindpunt van de aanbieder erin.

    Dit is niets meer dan `cloud.S3Bestemming` met de voorinstelling ingevuld,
    zodat de eindpunten op één plek staan en niet per machine verschillen.
    """
    vooraf = s3_voorinstellingen(naam=naam)
    return cloud.S3Bestemming(vooraf["eindpunt"], emmer, sleutel_id, geheim,
                              regio=vooraf["regio"], voorvoegsel=voorvoegsel)


# ---------------------------------------------------------------------------
# 72: dezelfde structuur als op de SSD
# ---------------------------------------------------------------------------

def spiegel_structuur(bron_paden, cloud_wortel: str | Path) -> dict:
    """72 — Zet de mappenstructuur van de SSD één op één in de cloud.

    `bron_paden` zijn de paden van de bestanden zoals ze op de SSD staan. De
    relatieve opbouw blijft gelijk; alleen de wortel verandert. Rare tekens
    worden vervangen zodat er geen extra mapniveau ontstaat.
    """
    wortel = Path(str(cloud_wortel))
    mappen: list[str] = []
    for bron in bron_paden:
        delen = [deel for deel in Path(str(bron)).parts if deel not in ("/", "\\")]
        veilig = [_schoon(deel) for deel in delen]
        doel = wortel.joinpath(*veilig)
        map_ = doel.parent.as_posix()
        if map_ not in mappen:
            mappen.append(map_)
    return {"cloud_wortel": wortel.as_posix(), "mappen": mappen,
            "diepte": max((len(Path(m).relative_to(wortel).parts) for m in mappen), default=0),
            "tekst": f"{len(mappen)} map(pen) onder {wortel}."}


def _schoon(naam: str) -> str:
    """Maak één paddeel veilig: geen schuine strepen, geen stuurtekens."""
    veilig = re.sub(r"[^A-Za-z0-9._ -]+", "_", str(naam)).strip("._- ")
    return veilig or "_"


# ---------------------------------------------------------------------------
# 73-74: in welke volgorde, en wanneer mag het de deur uit
# ---------------------------------------------------------------------------

def slimme_uploadvolgorde(bestanden, *, modus: str = "klein_eerst") -> list[dict]:
    """73 — Zet kleine bestanden eerst, of juist de belangrijkste scènes.

    `bestanden` zijn regels met `naam`, `bytes` en eventueel `belangrijk` (waar bij
    ``belangrijk_eerst``) of `scène`. Een onbekende modus valt terug op klein
    eerst in plaats van stil iets anders te doen.
    """
    lijst = list(bestanden)
    if modus == "groot_eerst":
        return sorted(lijst, key=lambda b: int(b.get("bytes", 0)), reverse=True)
    if modus == "belangrijk_eerst":
        return sorted(lijst, key=lambda b: (not bool(b.get("belangrijk")), int(b.get("bytes", 0))))
    return sorted(lijst, key=lambda b: int(b.get("bytes", 0)))


def upload_na_goedkeuring(taken, goedkeuringen: dict) -> dict:
    """74 — Alleen uploaden wat een tweede persoon heeft goedgekeurd.

    `goedkeuringen` is een tabel productie → naam van de keurmeester (of ``None``).
    Taken van een productie zonder goedkeuring blijven staan; er wordt niet in
    stilte toch geüpload.
    """
    vrijgegeven, tegengehouden = [], []
    for taak in taken:
        productie = str(taak.get("shoot", ""))
        keurmeester = goedkeuringen.get(productie)
        if keurmeester:
            vrijgegeven.append({**taak, "goedgekeurd_door": keurmeester})
        else:
            tegengehouden.append(taak)
    return {"vrijgegeven": vrijgegeven, "tegengehouden": tegengehouden,
            "tekst": (f"{len(vrijgegeven)} taak/taken vrijgegeven, "
                      f"{len(tegengehouden)} wacht(en) op goedkeuring.")}


# ---------------------------------------------------------------------------
# 75-76: geschiedenis en nooit twee keer hetzelfde
# ---------------------------------------------------------------------------

def uploadgeschiedenis(gebeurtenissen) -> dict:
    """75 — Per bestand wanneer het is geüpload en naar welke dienst.

    `gebeurtenissen` zijn regels met `bestand`, `dienst` en `tijd` (ISO-tekenreeks).
    Per bestand komt er een tijdlijn, oudste eerst.
    """
    per_bestand: dict[str, list[dict]] = {}
    for regel in gebeurtenissen:
        naam = str(regel.get("bestand", ""))
        if not naam:
            continue
        per_bestand.setdefault(naam, []).append(
            {"dienst": str(regel.get("dienst", "?")), "tijd": str(regel.get("tijd", ""))})
    for naam in per_bestand:
        per_bestand[naam].sort(key=lambda r: r["tijd"])
    return {"per_bestand": dict(sorted(per_bestand.items())),
            "bestanden": len(per_bestand),
            "upload_momenten": sum(len(v) for v in per_bestand.values())}


def dubbele_upload(lokale_bestanden, cloud_bestanden) -> dict:
    """76 — Staat dit bestand al in de cloud, voordat je begint?

    Vergelijkt op SHA-256 als die er is, anders op naam en grootte. Wat al
    aanwezig is hoeft niet nog eens en wat nieuw is moet er nog heen.
    """
    cloud_index = {_sleutel(b): b for b in cloud_bestanden}
    nieuw, aanwezig = [], []
    for bestand in lokale_bestanden:
        bestaand = cloud_index.get(_sleutel(bestand))
        if bestaand is None:
            nieuw.append(bestand)
        else:
            aanwezig.append(bestand)
    return {"nieuw": nieuw, "aanwezig": aanwezig,
            "tekst": (f"{len(nieuw)} nieuw, {len(aanwezig)} staan al in de cloud.")}


def _sleutel(bestand: dict) -> str:
    """Een bestand identificeren: op hash als die er is, anders op naam en grootte."""
    digest = str(bestand.get("sha256", "")).strip()
    if digest:
        return "sha:" + digest.casefold()
    return f"ng:{str(bestand.get('naam', '')).casefold()}:{int(bestand.get('bytes', 0))}"


# ---------------------------------------------------------------------------
# 77-78: ruimte bewaken en versleutelen
# ---------------------------------------------------------------------------

def opslaglimiet(gebruikt_bytes: int, limiet_bytes: int, *,
                 drempel: float = OPSLAG_DREMPEL) -> dict:
    """77 — Waarschuwen wanneer de cloudopslag bijna vol is.

    Rekent het deel dat gebruikt is uit en zegt of dat over de drempel komt.
    Een limiet van nul is geen limiet: dan is er niets te bewaken.
    """
    if limiet_bytes <= 0:
        return {"vrij": None, "deel": None, "bijna_vol": False,
                "tekst": "Geen limiet bekend; er valt niets te bewaken."}
    vrij = limiet_bytes - gebruikt_bytes
    deel = gebruikt_bytes / limiet_bytes
    bijna_vol = deel >= drempel
    return {"gebruikt": gebruikt_bytes, "limiet": limiet_bytes, "vrij": max(vrij, 0),
            "deel": round(deel, 4), "bijna_vol": bijna_vol,
            "tekst": (f"{(1 - deel) * 100:.1f}% vrij — let op, bijna vol." if bijna_vol
                      else f"{(1 - deel) * 100:.1f}% vrij.")}


def sleutelafdruk(sleutel: str) -> str:
    """78 — De afdruk van een sleutel, om aan de klant te kunnen geven.

    Alleen de afdruk, nooit de sleutel zelf: daarmee kan gecontroleerd worden of
    de juiste sleutel is gebruikt zonder dat de sleutel zelf rondgaat.
    """
    if not sleutel:
        raise SyncError("Een lege sleutel beveiligt niets.")
    return hashlib.sha256(sleutel.encode("utf-8")).hexdigest()


def _sleutelstroom(sleutel: str, lengte: int) -> bytes:
    """Een keystream uit de sleutel: SHA-256 van sleutel plus bloknummer.

    Dit is een eigen, eenvoudige stroomcijfer op basis van de standaardbibliotheek
    (geen extra pakket). Het is genoeg om materiaal mee af te schermen voor verzending
    en om de klant de sleutel apart te geven; het is geen vervanging voor een
    goedgekeurd crypto-pakket.
    """
    uit = bytearray()
    teller = 0
    while len(uit) < lengte:
        uit += hashlib.sha256(sleutel.encode("utf-8") + teller.to_bytes(8, "big")).digest()
        teller += 1
    return bytes(uit[:lengte])


def versleutel(inhoud: bytes, sleutel: str) -> bytes:
    """78 — Versleutel bytes met de meegegeven sleutel (omkeerbaar met `ontsleutel`)."""
    if not sleutel:
        raise SyncError("Zonder sleutel wordt er niets versleuteld.")
    stroom = _sleutelstroom(sleutel, len(inhoud))
    return bytes(a ^ b for a, b in zip(inhoud, stroom))


def ontsleutel(inhoud: bytes, sleutel: str) -> bytes:
    """78 — Draai de versleuteling terug (hetzelfde stroomcijfer)."""
    return versleutel(inhoud, sleutel)


def versleuteld_verzenden(bron_map: str | Path, doel_map: str | Path, sleutel: str) -> dict:
    """78 — Versleutel een hele map en zet hem klaar voor verzending.

    Elk bestand wordt even vaak gelezen als geschreven; de bron blijft staan. Aan
    het eind staat de afdruk van de sleutel erbij, zodat de klant kan zien dat hij
    de juiste sleutel heeft gekregen.
    """
    bron = Path(bron_map)
    if not bron.is_dir():
        raise SyncError(f"{bron} bestaat niet; er valt niets te versleutelen.")
    doel = Path(doel_map)
    doel.mkdir(parents=True, exist_ok=True)
    bestanden = []
    for pad in sorted(p for p in bron.rglob("*") if p.is_file()):
        cipher = versleutel(pad.read_bytes(), sleutel)
        uit = doel / (pad.relative_to(bron).as_posix() + ".enc")
        uit.parent.mkdir(parents=True, exist_ok=True)
        uit.write_bytes(cipher)
        bestanden.append({"bron": str(pad), "doel": str(uit), "bytes": len(cipher)})
    return {"bestanden": bestanden, "aantal": len(bestanden),
            "sleutelafdruk": sleutelafdruk(sleutel),
            "tekst": f"{len(bestanden)} bestand(en) versleuteld; geef de sleutel apart aan de klant."}


# ---------------------------------------------------------------------------
# 79-80: opruimen en delen
# ---------------------------------------------------------------------------

def cloudopruiming(vermeldingen, *, beleid: str = "verwijderen", ouder_dan_dagen: int = 90,
                   nu: datetime | None = None) -> dict:
    """79 — Oude uploads volgens beleid verwijderen of naar koud archief verplaatsen.

    `vermeldingen` zijn regels met `productie` en `datum` (jjjj-mm-dd). Wat ouder is
    dan `ouder_dan_dagen` gaat de opruimlijst op; `beleid` bepaalt of dat `verwijderen`
    is of `koel` (naar koud archief). Er wordt niets verwijderd — alleen aangewezen.
    """
    nu = nu or datetime.now()
    verwijderen, koel = [], []
    for regel in vermeldingen:
        moment = datetime.strptime(str(regel.get("datum", ""))[:10], "%Y-%m-%d")
        if (nu - moment).days < ouder_dan_dagen:
            continue
        (koel if beleid == "koel" else verwijderen).append(regel)
    return {"verwijderen": verwijderen, "koel": koel, "beleid": beleid,
            "tekst": (f"{len(verwijderen)} te verwijderen, {len(koel)} naar koud archief "
                      f"(ouder dan {ouder_dan_dagen} dagen).")}


def deelbare_link(productie: str, *, basis: str = "https://cloud.werdensmedia.nl/d/",
                  token: str | None = None) -> dict:
    """80 — Maak een deelbare link per productie voor de klant.

    De productienaam wordt een nette stuknaam; de token maakt de link uniek. Zonder
    opgegeven token wordt er één uit de naam en de klok getrokken, zodat de functie
    zonder netwerk en zonder toeval-determinisme te toetsen valt.
    """
    stuk = _schoon(productie.strip().lower().replace(" ", "-")).casefold() or "productie"
    if token is None:
        token = hashlib.sha256(f"{productie}|{datetime.now().isoformat()}".encode()).hexdigest()[:16]
    link = f"{basis.rstrip('/')}/{stuk}-{token}"
    return {"productie": productie, "stuk": stuk, "token": token, "link": link}


# ---------------------------------------------------------------------------
# 81-83: rapport, hervatten en het juiste uur
# ---------------------------------------------------------------------------

def uploadrapport_dag(voltooide, wachtende, *, datum: str = "") -> dict:
    """81 — Zien welke producties volledig zijn overgezet.

    Voegt de voltooide en de nog wachtende taken samen per productie. Een productie
    heet `volledig` als er vandaag iets van binnen is en er niets meer wacht. Met
    `datum` beperk je je tot die dag (jjjj-mm-dd).
    """
    per_productie: dict[str, dict] = {}
    for taak in voltooide:
        moment = str(taak.get("completed_utc", ""))
        if datum and moment[:10] != datum:
            continue
        productie = str(taak.get("shoot", "?"))
        rij = per_productie.setdefault(productie, {"voltooid": 0, "wachtend": 0, "bytes": 0})
        rij["voltooid"] += 1
        rij["bytes"] += int(taak.get("bytes", 0) or 0)
    for taak in wachtende:
        productie = str(taak.get("shoot", "?"))
        rij = per_productie.setdefault(productie, {"voltooid": 0, "wachtend": 0, "bytes": 0})
        rij["wachtend"] += 1
    for rij in per_productie.values():
        rij["volledig"] = rij["wachtend"] == 0 and rij["voltooid"] > 0
    volledig = sorted(p for p, r in per_productie.items() if r["volledig"])
    return {"per_productie": dict(sorted(per_productie.items())), "volledig": volledig,
            "tekst": (f"{len(volledig)} van {len(per_productie)} productie(s) volledig overgezet.")}


def hervat_na_storing(taken) -> dict:
    """82 — Ga verder waar de upload stopte.

    Zoekt de oudste taak die nog moet en geeft de hervatlijst terug in de volgorde
    waarin verder gegaan wordt. Voltooide taken worden overgeslagen; een taak die
    definitief mislukt is blijft erin staan zodat hij niet stil verdwijnt.
    """
    open_taken = [t for t in taken if str(t.get("status", "")) != "voltooid"]
    open_taken.sort(key=lambda t: str(t.get("added_utc", "")))
    start = open_taken[0] if open_taken else None
    return {"hervat": open_taken, "aantal": len(open_taken),
            "startpunt": (str(start.get("card_id", "?")) if start else None),
            "tekst": ("Er staat niets meer open." if not open_taken else
                      f"Hervat bij {start.get('card_id', '?')}; nog {len(open_taken)} taak/taken.")}


def nachtvenster(nu: datetime, *, start_uur: int = 22, eind_uur: int = 6) -> dict:
    """83 — Horen deze uploads binnen kantooruren of juist 's nachts?

    Het venster loopt van `start_uur` tot `eind_uur` en mag over middernacht heen
    (22 tot 6 is de standaard). De uitkomst zegt of het nu binnen dat venster valt.
    """
    uur = nu.hour
    if start_uur <= eind_uur:
        binnen = start_uur <= uur < eind_uur
    else:  # venster over middernacht
        binnen = uur >= start_uur or uur < eind_uur
    return {"uur": uur, "start_uur": start_uur, "eind_uur": eind_uur, "binnen_venster": binnen,
            "tekst": ("Binnen het uploadvenster." if binnen else
                      "Buiten het uploadvenster; grote dagen wachten.")}


# ---------------------------------------------------------------------------
# 84-86: accounts, controle en voorrang
# ---------------------------------------------------------------------------

def accounts_per_klant(accounts) -> dict:
    """84 — Een eigen cloudaccount per klant of per productie.

    `accounts` zijn regels met `naam` (de account), `klant` en `dienst`. Levert de
    accounts per klant en meldt dubbele accountnamen, want twee keer dezelfde naam
    is één keer te veel om uit elkaar te houden.
    """
    per_klant: dict[str, list[dict]] = {}
    gezien: dict[str, int] = {}
    for account in accounts:
        naam = str(account.get("naam", ""))
        gezien[naam] = gezien.get(naam, 0) + 1
        per_klant.setdefault(str(account.get("klant", "Onbekend")), []).append(account)
    dubbel = sorted(naam for naam, aantal in gezien.items() if aantal > 1)
    return {"per_klant": dict(sorted(per_klant.items())), "dubbel": dubbel,
            "tekst": ("Alle accountnamen zijn uniek." if not dubbel else
                      "Dubbele accountnaam: " + ", ".join(dubbel) + ".")}


def cloudcontrole(cloud_bestanden, verwacht: dict) -> dict:
    """85 — Is het bestand in de cloud onveranderd gebleven?

    `verwacht` is een tabel bestandsnaam → SHA-256 zoals de ingest hem vastlegde.
    `cloud_bestanden` zijn regels met `naam` en `sha256` uit de cloud. Wat afwijkt of
    ontbreekt wordt apart gemeld; er wordt niets stil goedgekeurd.
    """
    aanwezig = {str(b.get("naam", "")): str(b.get("sha256", "")) for b in cloud_bestanden}
    afwijkend, ontbrekend, goed = [], [], []
    for naam, digest in verwacht.items():
        if naam not in aanwezig:
            ontbrekend.append(naam)
        elif aanwezig[naam].casefold() != str(digest).casefold():
            afwijkend.append(naam)
        else:
            goed.append(naam)
    return {"onveranderd": sorted(goed), "afwijkend": sorted(afwijkend),
            "ontbrekend": sorted(ontbrekend),
            "tekst": (f"{len(goed)} onveranderd, {len(afwijkend)} afwijkend, "
                      f"{len(ontbrekend)} ontbrekend.")}


def spoedupload(taken, *, productie: str) -> list[dict]:
    """86 — Geef één productie voorrang bij een deadline.

    De taken van die productie schuiven naar voren, de rest blijft in zijn eigen
    volgorde staan. Er verandert niets aan de inhoud van de taken zelf.
    """
    spoed = [t for t in taken if str(t.get("shoot", "")) == productie]
    rest = [t for t in taken if str(t.get("shoot", "")) != productie]
    return spoed + rest


# ---------------------------------------------------------------------------
# De optielijst en de beschrijving
# ---------------------------------------------------------------------------

#: (nummer, titel, functienaam) van groep E — Cloudplatformen en synchronisatie.
OPTIES = (
    (70, "Dropbox en Box", "extra_synchronisatiediensten"),
    (71, "Eigen S3-opslag", "s3_voorinstellingen"),
    (72, "Cloudstructuur spiegelen", "spiegel_structuur"),
    (73, "Slimme uploadvolgorde", "slimme_uploadvolgorde"),
    (74, "Upload na goedkeuring", "upload_na_goedkeuring"),
    (75, "Uploadgeschiedenis", "uploadgeschiedenis"),
    (76, "Dubbele upload voorkomen", "dubbele_upload"),
    (77, "Opslaglimiet bewaken", "opslaglimiet"),
    (78, "Versleuteld verzenden", "versleuteld_verzenden"),
    (79, "Cloudopruiming", "cloudopruiming"),
    (80, "Deelbare link", "deelbare_link"),
    (81, "Uploadrapport per dag", "uploadrapport_dag"),
    (82, "Herstart na internetstoring", "hervat_na_storing"),
    (83, "Uploads 's nachts", "nachtvenster"),
    (84, "Meerdere cloudaccounts", "accounts_per_klant"),
    (85, "Cloudcontrole", "cloudcontrole"),
    (86, "Spoedupload", "spoedupload"),
)


def beschrijf() -> str:
    """Een leesbare tabel van groep E voor op de opdrachtregel."""
    regels = ["Cloudplatformen en synchronisatie (250-boek 70-86)", "",
              f"{'NR':<4}{'FUNCTIE':<32}TITEL"]
    for nummer, titel, functie in OPTIES:
        regels.append(f"{nummer:<4}{functie:<32}{titel}")
    return "\n".join(regels)
