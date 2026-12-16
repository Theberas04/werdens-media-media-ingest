"""Accounts, sleutels en beveiliging: groep F van het 250-boek (opties 87-103).

Deze module bouwt de beveiligingskant rond het account: naast het wachtwoord
(`accounts.py`) komen er sleutelhangers met een pincode, sessies die je van
afstand kunt afsluiten, rechten die aan tijd en machine gebonden zijn,
licentiesleutels per werkstation, een afgeschermde gegevensmap, een echte
back-up van de accounts, noodtoegang, een rolgeschiedenis en een
machinegebonden licentie met overdracht.

Wat al in `accounts.py` zit (rollen, rechten, PBKDF2-wachtwoorden, blokkade na
vijf pogingen, het wachtwoordbeleid en het verzegelde logboek) wordt hier niet
overgedaan, maar aangeroepen: `rechten_op_machine` vertrekt bijvoorbeeld van
`accounts.can` en breidt dat alleen uit waar een machine dat vraagt.

Alles werkt met de standaardbibliotheek en schrijft uitsluitend in mappen die de
aanroeper zelf aanwijst.
"""
from __future__ import annotations

import hashlib
import hmac
import json
import os
import platform
import secrets
import shutil
import stat
import subprocess
from datetime import datetime, time as dt_time, timedelta
from pathlib import Path

from applicatie import accounts
#: Lengte van een pincode op een sleutelhanger.
PIN_LENGTE = 6
#: Na zoveel mislukte pincodes weigert de sleutelhanger nog verder te proberen.
PIN_POGINGEN = 3
#: Na zoveel minuten zonder activiteit vergrendelt het scherm vanzelf.
SESSIE_TIMEOUT_MINUTEN = 15
#: Het productgeheim waarmee licentiesleutels ondertekend worden.
LICENTIE_GEHEIM = "werdens-media-ingest-licentie-2026"
#: Aantal bytes entropie in een noodtoegangsleutel.
NOODSLEUTEL_BYTES = 32

#: De opties van deze groep: nummer, titel en de functie of klasse die het werk doet.
OPTIES = (
    (87, "Sleutelhanger of pincode", "Sleutelhangerkluis"),
    (88, "Sessieoverzicht", "Sessiebeheer.actief"),
    (89, "Sessie op afstand beëindigen", "Sessiebeheer.beeindig"),
    (90, "Rechten op tijdvenster", "binnen_tijdvenster"),
    (91, "Rechten per machine", "rechten_op_machine"),
    (94, "Vergrendeling bij inactiviteit", "vergrendeld"),
    (95, "Sleutelbeheer", "Sleutelregister.uitgeven"),
    (96, "Beveiligde gegevensmap", "beveilig_map"),
    (97, "Back-up van accounts", "maak_accountbackup"),
    (98, "Noodtoegang", "genereer_noodtoegang"),
    (100, "Rolgeschiedenis", "rolgeschiedenis"),
    (102, "Machinegebonden licentie", "licentie_voor_machine"),
    (103, "Licentie overdragen", "Sleutelregister.draag_over"),
)


# --------------------------------------------------------------------------
# Gedeelde hulpjes: verifieren en wegschrijven
# --------------------------------------------------------------------------

def _moment(nu: datetime | None) -> datetime:
    """Het opgegeven moment, of anders nu."""
    return nu or datetime.now()


def _hash(waarde: str) -> str:
    """Een korte waarde (pincode, noodtoegangsleutel) veilig opslaan met PBKDF2.

    Anders dan een wachtwoord mag een pincode kort zijn; daarom staat de
    verifier hier los van `accounts.hash_password`, dat een minimum van acht
    tekens eist.
    """
    zout = secrets.token_bytes(16)
    digest = hashlib.pbkdf2_hmac("sha256", waarde.encode("utf-8"), zout, 100_000)
    return f"pbkdf2_sha256$100000${zout.hex()}${digest.hex()}"


def _verifieer(opgeslagen: str, waarde: str) -> bool:
    """Klopt deze waarde bij de opgeslagen verifier?"""
    try:
        algoritme, iteraties, zout_hex, digest_hex = opgeslagen.split("$")
        if algoritme != "pbkdf2_sha256":
            return False
        digest = hashlib.pbkdf2_hmac("sha256", waarde.encode("utf-8"),
                                     bytes.fromhex(zout_hex), int(iteraties))
    except (ValueError, AttributeError):
        return False
    return hmac.compare_digest(digest.hex(), digest_hex)


def _lees_json(pad: Path, standaard: dict) -> dict:
    if not pad.is_file():
        return dict(standaard)
    try:
        return json.loads(pad.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return dict(standaard)


def _schrijf_json(pad: Path, data: dict) -> None:
    """Schrijf JSON weg via een tijdelijk bestand, zodat een crash niets breekt."""
    pad.parent.mkdir(parents=True, exist_ok=True)
    tijdelijk = pad.with_suffix(pad.suffix + ".tmp")
    tijdelijk.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")
    tijdelijk.replace(pad)


# --------------------------------------------------------------------------
# 87: sleutelhanger of pincode
# --------------------------------------------------------------------------

def maak_pincode(lengte: int = PIN_LENGTE) -> str:
    """Een willekeurige pincode van cijfers; zonder 0 en 1 vooraan te vermijden."""
    if lengte <= 0:
        raise ValueError("De lengte van een pincode moet groter dan nul zijn")
    return "".join(secrets.choice("0123456789") for _ in range(lengte))


class Sleutelhangerkluis:
    """87 — Sleutelhangers per gebruiker, elk met een eigen pincode.

    Een sleutelhanger is een apparaat dat bij de gebruiker hoort; de pincode
    wordt alleen als verifier bewaard. De pincode zelf komt één keer terug bij
    het uitgeven en is daarna niet meer op te vragen.
    """

    def __init__(self, pad: str | Path):
        self.pad = Path(pad)

    def _laad(self) -> list[dict]:
        return list(_lees_json(self.pad, {"sleutelhangers": []}).get("sleutelhangers", []))

    def _bewaar(self, sleutelhangers: list[dict]) -> None:
        _schrijf_json(self.pad, {"sleutelhangers": sleutelhangers})

    def uitgeef(self, gebruiker: str, *, apparaat: str = "", pin: str | None = None) -> dict:
        """Geef een sleutelhanger uit en geef de pincode één keer terug."""
        if not str(gebruiker).strip():
            raise ValueError("Een sleutelhanger hoort bij een gebruiker")
        pincode = pin or maak_pincode()
        if not pincode.isdigit() or len(pincode) < 4:
            raise ValueError("Kies een pincode van minimaal vier cijfers")
        sleutelhangers = self._laad()
        record = {
            "id": secrets.token_hex(4),
            "gebruiker": str(gebruiker).strip(),
            "apparaat": str(apparaat).strip(),
            "pin": _hash(pincode),
            "pogingen": 0,
            "uitgegeven": _moment(None).isoformat(timespec="seconds"),
        }
        sleutelhangers.append(record)
        self._bewaar(sleutelhangers)
        return {"id": record["id"], "gebruiker": record["gebruiker"],
                "apparaat": record["apparaat"], "pin": pincode}

    def aanmelden(self, sleutelhanger_id: str, pin: str) -> bool:
        """Meld aan met apparaat en pincode; na te veel pogingen volgt weigering."""
        sleutelhangers = self._laad()
        for record in sleutelhangers:
            if record["id"] != sleutelhanger_id:
                continue
            if record.get("pogingen", 0) >= PIN_POGINGEN:
                raise PermissionError("Deze sleutelhanger is na te veel pogingen geblokkeerd.")
            if _verifieer(record["pin"], pin):
                record["pogingen"] = 0
                self._bewaar(sleutelhangers)
                return True
            record["pogingen"] = record.get("pogingen", 0) + 1
            self._bewaar(sleutelhangers)
            return False
        raise KeyError(f"Onbekende sleutelhanger: {sleutelhanger_id}")

    def intrekken(self, sleutelhanger_id: str) -> dict:
        """Trek een sleutelhanger in; hij is daarna niet meer bruikbaar."""
        sleutelhangers = self._laad()
        over = [r for r in sleutelhangers if r["id"] != sleutelhanger_id]
        if len(over) == len(sleutelhangers):
            raise KeyError(f"Onbekende sleutelhanger: {sleutelhanger_id}")
        self._bewaar(over)
        return {"ingetrokken": sleutelhanger_id}


# --------------------------------------------------------------------------
# 88 & 89: sessies bekijken en beeindigen
# --------------------------------------------------------------------------

class Sessiebeheer:
    """88/89 — Wie is aangemeld, op welke machine, en hoe sluit je iemand af?

    Een sessie is een regel met gebruiker, machine, het moment van aanmelden en
    het moment van de laatste activiteit. Zonder activiteit binnen de time-out
    telt een sessie als verlopen. Beëindigen haalt de regel echt weg.
    """

    def __init__(self, pad: str | Path):
        self.pad = Path(pad)

    def _laad(self) -> list[dict]:
        return list(_lees_json(self.pad, {"sessies": []}).get("sessies", []))

    def _bewaar(self, sessies: list[dict]) -> None:
        _schrijf_json(self.pad, {"sessies": sessies})

    def start(self, gebruiker: str, machine: str, *, nu: datetime | None = None) -> dict:
        """Begin een sessie voor deze gebruiker op deze machine."""
        moment = _moment(nu).isoformat(timespec="seconds")
        sessies = self._laad()
        sessie = {"id": secrets.token_hex(6), "gebruiker": str(gebruiker).strip(),
                  "machine": str(machine).strip(), "gestart": moment, "laatst": moment}
        sessies.append(sessie)
        self._bewaar(sessies)
        return dict(sessie)

    def raak_aan(self, sessie_id: str, *, nu: datetime | None = None) -> dict:
        """Hou een sessie levend: de laatste activiteit schuift op."""
        moment = _moment(nu).isoformat(timespec="seconds")
        sessies = self._laad()
        for sessie in sessies:
            if sessie["id"] == sessie_id:
                sessie["laatst"] = moment
                self._bewaar(sessies)
                return dict(sessie)
        raise KeyError(f"Onbekende sessie: {sessie_id}")

    def _verlopen(self, sessie: dict, nu: datetime, timeout_minuten: int) -> bool:
        laatste = datetime.fromisoformat(sessie["laatst"])
        return (nu - laatste) > timedelta(minutes=timeout_minuten)

    def actief(self, *, nu: datetime | None = None,
               timeout_minuten: int = SESSIE_TIMEOUT_MINUTEN) -> list[dict]:
        """De sessies die nu geldig zijn: de laatste activiteit ligt binnen de time-out."""
        nu = _moment(nu)
        return [dict(sessie) for sessie in self._laad()
                if not self._verlopen(sessie, nu, timeout_minuten)]

    def overzicht(self, *, nu: datetime | None = None,
                  timeout_minuten: int = SESSIE_TIMEOUT_MINUTEN) -> list[str]:
        """88 — Een leesbare lijst van wie nu is aangemeld en op welke machine."""
        nu = _moment(nu)
        regels = [f"{'GEBRUIKER':<20}{'MACHINE':<24}{'SINDS':<22}STATUS"]
        for sessie in self._laad():
            verlopen = self._verlopen(sessie, nu, timeout_minuten)
            status = "verlopen" if verlopen else "actief"
            regels.append(f"{sessie['gebruiker']:<20}{sessie['machine']:<24}"
                          f"{sessie['gestart']:<22}{status}")
        if len(regels) == 1:
            regels.append("(geen sessies)")
        return regels

    def beeindig(self, sessie_id: str, *, door: str = "", nu: datetime | None = None) -> dict:
        """89 — Sluit een sessie op afstand af en meld wie dat deed en wanneer."""
        sessies = self._laad()
        gezocht = next((s for s in sessies if s["id"] == sessie_id), None)
        if gezocht is None:
            raise KeyError(f"Onbekende sessie: {sessie_id}")
        self._bewaar([s for s in sessies if s["id"] != sessie_id])
        return {"gesloten": gezocht["gebruiker"], "machine": gezocht["machine"],
                "door": str(door).strip() or "beheerder",
                "wanneer": _moment(nu).isoformat(timespec="seconds")}


# --------------------------------------------------------------------------
# 90 & 91: rechten aan tijd en machine binden
# --------------------------------------------------------------------------

def binnen_tijdvenster(nu: datetime | None = None, *, dagen: tuple[int, ...] = (0, 1, 2, 3, 4),
                       van: str = "08:00", tot: str = "17:00") -> dict:
    """90 — Mag er nu gewerkt worden binnen dit venster?

    `dagen` zijn weekdagen (0 = maandag, 6 = zondag). `van` en `tot` zijn
    kloktijden als 'UU:MM'. Buiten het venster rekent de functie uit wanneer het
    weer opengaat, zodat de melding concreet is.
    """
    nu = _moment(nu)

    def klok(tekst: str) -> dt_time:
        uur, minuut = tekst.split(":")
        return dt_time(int(uur), int(minuut))

    begin, eind = klok(van), klok(tot)
    if eind <= begin:
        raise ValueError("Het einde van het venster moet na het begin liggen")
    weekdagen = set(dagen)
    binnen = nu.weekday() in weekdagen and begin <= nu.time() < eind
    if binnen:
        return {"toegestaan": True, "nu": nu.isoformat(timespec="seconds"),
                "volgende": None, "tekst": f"Toegang is open tot {tot}."}
    volgende = None
    for verschuiving in range(0, 15):
        dag = (nu + timedelta(days=verschuiving)).date()
        if dag.weekday() not in weekdagen:
            continue
        kandidaat = datetime.combine(dag, begin)
        if kandidaat > nu:
            volgende = kandidaat
            break
    return {"toegestaan": False, "nu": nu.isoformat(timespec="seconds"),
            "volgende": volgende.isoformat(timespec="seconds") if volgende else None,
            "tekst": (f"Buiten het tijdvenster; weer open op {volgende.strftime('%d-%m om %H:%M')}."
                      if volgende else "Buiten het tijdvenster; geen opening in zicht.")}


#: Extra of ingetrokken rechten per machine, bovenop de rol uit `accounts.py`.
MACHINE_RECHTEN: dict[str, dict] = {
    "beheer-werkstation": {
        "extra": (accounts.SETTINGS_MANAGE,),
        "geweigerd": (),
    },
    "set-laptop": {
        "extra": (),
        "geweigerd": (accounts.SETTINGS_MANAGE,),
    },
}


def rechten_op_machine(rol: str, machine: str, *,
                       tabel: dict[str, dict] | None = None) -> frozenset:
    """91 — De bevoegdheden van deze rol op déze machine.

    De rol uit `accounts.py` is het vertrekpunt; de machine voegt toe of neemt
    weg. Zo mag dezelfde gebruiker op het beheerwerkstation meer dan op de
    setlaptop, zonder dat er een tweede rol nodig is.
    """
    tabel = MACHINE_RECHTEN if tabel is None else tabel
    basis = set(accounts.ROLES.get(rol, {}).get("capabilities", frozenset()))
    afspraak = tabel.get(str(machine), {})
    basis |= set(afspraak.get("extra", ()))
    basis -= set(afspraak.get("geweigerd", ()))
    return frozenset(basis)


def mag_op_machine(rol: str, machine: str, bevoegdheid: str, *,
                   tabel: dict[str, dict] | None = None) -> bool:
    """91 — Mag deze rol deze bevoegdheid op deze machine uitoefenen?"""
    return bevoegdheid in rechten_op_machine(rol, machine, tabel=tabel)


# --------------------------------------------------------------------------
# 94: vergrendeling bij inactiviteit
# --------------------------------------------------------------------------

def vergrendeld(laatste_activiteit: datetime | str, *, nu: datetime | None = None,
                timeout_minuten: int = SESSIE_TIMEOUT_MINUTEN) -> dict:
    """94 — Is het scherm vergrendeld op grond van inactiviteit?

    Geeft terug of er vergrendeld moet worden, hoe lang het al stil is en hoeveel
    minuten er nog resten voordat dat gebeurt.
    """
    nu = _moment(nu)
    if isinstance(laatste_activiteit, str):
        laatste_activiteit = datetime.fromisoformat(laatste_activiteit)
    inactief = (nu - laatste_activiteit).total_seconds() / 60
    op_slot = inactief >= timeout_minuten
    rest = max(0.0, timeout_minuten - inactief)
    return {"vergrendeld": op_slot, "inactief_minuten": round(inactief, 1),
            "rest_minuten": round(rest, 1), "timeout": timeout_minuten,
            "tekst": ("Vergrendeld na te lange inactiviteit."
                      if op_slot else f"Scherm vergrendelt over {rest:.0f} minuten.")}


# --------------------------------------------------------------------------
# 95, 102 & 103: licenties per machine, uitgeven, intrekken en overdragen
# --------------------------------------------------------------------------

def machine_id(*, bron: str | None = None) -> str:
    """102 — Een vaste vingerafdruk van deze machine.

    Op Linux wordt `/etc/machine-id` gebruikt; bestaat dat niet, dan valt de
    functie terug op hostnaam en systeem. Met `bron` kun je een eigen waarde
    meegeven (handig voor een test). De uitkomst is een korte hex-tekst.
    """
    if bron is not None:
        tekst = bron
    else:
        bestand = Path("/etc/machine-id")
        if bestand.is_file():
            tekst = bestand.read_text(encoding="utf-8").strip()
        else:
            tekst = f"{platform.node()}|{platform.system()}|{platform.machine()}"
    return hashlib.sha256(tekst.encode("utf-8")).hexdigest()[:32]


def licentie_voor_machine(mid: str, *, eigenaar: str = "") -> str:
    """102 — Een sleutel die alleen bij deze machine hoort.

    De sleutel draagt een deel van de machine-vingerafdruk en een HMAC over die
    vingerafdruk. Verandert de machine, dan klopt de handtekening niet meer.
    `eigenaar` gaat niet de sleutel in maar hoort bij het register.
    """
    handtekening = hmac.new(LICENTIE_GEHEIM.encode("utf-8"), mid.encode("utf-8"),
                            hashlib.sha256).hexdigest()
    return f"WM-{mid[:12]}-{handtekening[:24]}"


def licentie_geldig(sleutel: str, mid: str) -> bool:
    """102 — Hoort deze sleutel bij deze machine?"""
    return hmac.compare_digest(str(sleutel), licentie_voor_machine(mid))


class Sleutelregister:
    """95/103 — Licentiesleutels per werkstation uitgeven, intrekken en overdragen.

    Elke sleutel hoort bij één machine. Intrekken zet hem op inactief; overdragen
    trekt de oude in en geeft direct een nieuwe uit voor de vervangende machine.
    De sleutel zelf wordt bij het uitgeven echt berekend met
    `licentie_voor_machine`, dus hij is machinegebonden.
    """

    def __init__(self, pad: str | Path = "licentieregister.json"):
        self.pad = Path(pad)

    def _laad(self) -> list[dict]:
        return list(_lees_json(self.pad, {"sleutels": []}).get("sleutels", []))

    def _bewaar(self, sleutels: list[dict]) -> None:
        _schrijf_json(self.pad, {"sleutels": sleutels})

    def uitgeef(self, machine: str, *, eigenaar: str = "",
                nu: datetime | None = None) -> dict:
        """95 — Geef een machinegebonden sleutel uit voor dit werkstation."""
        machine = str(machine).strip()
        if not machine:
            raise ValueError("Geef een machine op waarvoor de sleutel geldt")
        sleutels = self._laad()
        record = {
            "sleutel": licentie_voor_machine(machine, eigenaar=eigenaar),
            "machine": machine,
            "eigenaar": str(eigenaar).strip(),
            "uitgegeven": _moment(nu).isoformat(timespec="seconds"),
            "actief": True,
            "geschiedenis": [],
        }
        sleutels.append(record)
        self._bewaar(sleutels)
        return dict(record)

    def toets(self, sleutel: str) -> dict:
        """95 — Bij welke machine hoort deze sleutel, en is hij nog geldig?"""
        for record in self._laad():
            if record["sleutel"] == sleutel:
                geldig = licentie_geldig(sleutel, record["machine"])
                return dict(record, geldig=geldig and record.get("actief", True))
        return {"sleutel": sleutel, "bekend": False, "geldig": False,
                "tekst": "Deze sleutel staat niet in het register."}

    def trek_in(self, sleutel: str, *, reden: str = "", nu: datetime | None = None) -> dict:
        """95 — Trek een sleutel in zodat hij niet meer werkt."""
        sleutels = self._laad()
        for record in sleutels:
            if record["sleutel"] == sleutel:
                record["actief"] = False
                record.setdefault("geschiedenis", []).append(
                    {"wat": "ingetrokken", "reden": str(reden).strip(),
                     "wanneer": _moment(nu).isoformat(timespec="seconds")})
                self._bewaar(sleutels)
                return dict(record)
        raise KeyError(f"Onbekende sleutel: {sleutel}")

    def actieve(self, machine: str | None = None) -> list[dict]:
        """95 — De nog geldige sleutels, desgewenst van één machine."""
        return [dict(r) for r in self._laad()
                if r.get("actief", True) and (machine is None or r["machine"] == machine)]

    def draag_over(self, sleutel: str, nieuwe_machine: str, *, wie: str = "",
                   nu: datetime | None = None) -> dict:
        """103 — Draag een licentie over naar een vervangende machine.

        De oude sleutel wordt ingetrokken en de nieuwe direct uitgegeven; de
        overdracht komt in de geschiedenis van de oude sleutel te staan.
        """
        oude = self.toets(sleutel)
        if not oude.get("bekend", True):
            raise KeyError(f"Onbekende sleutel: {sleutel}")
        if not oude["actief"]:
            raise ValueError("Deze sleutel is al ingetrokken; er valt niets over te dragen.")
        nieuwe = self.uitgeef(nieuwe_machine, eigenaar=oude.get("eigenaar", ""), nu=nu)
        sleutels = self._laad()
        for record in sleutels:
            if record["sleutel"] == sleutel:
                record["actief"] = False
                record.setdefault("geschiedenis", []).append(
                    {"wat": "overgedragen", "naar": str(nieuwe_machine).strip(),
                     "wie": str(wie).strip() or "beheerder",
                     "wanneer": _moment(nu).isoformat(timespec="seconds")})
        self._bewaar(sleutels)
        oude["actief"] = False
        return {"oud": oude, "nieuw": nieuwe}


# --------------------------------------------------------------------------
# 96: beveiligde gegevensmap
# --------------------------------------------------------------------------

def beveilig_map(pad: str | Path, *, runner=subprocess.run) -> dict:
    """96 — Scherm de gegevensmap af zodat alleen de eigenaar erbij kan.

    Op Linux en macOS gaat dat met rechten op de map zelf (700: alleen de eigenaar mag
    lezen, schrijven en betreden). Op Windows bestaan die rechten niet — daar zet
    ``icacls`` de erfenis uit en geeft alleen de eigen gebruiker toegang. De functie meldt
    wat er daarna werkelijk staat, niet wat er gevraagd was.
    """
    pad = Path(pad)
    pad.mkdir(parents=True, exist_ok=True)
    if os.name == "nt":
        gebruiker = os.environ.get("USERNAME") or os.environ.get("USER") or ""
        if not gebruiker:
            return {"pad": str(pad), "modus": "icacls", "beveiligd": False,
                    "tekst": "De gebruikersnaam is niet te bepalen; de map is niet afgeschermd."}
        opdracht = _icacls_opdracht(pad, gebruiker)
        uit = runner(opdracht, capture_output=True, text=True)
        gelukt = getattr(uit, "returncode", 1) == 0
        dicht = map_is_beveiligd(pad, runner=runner) if gelukt else False
        return {"pad": str(pad), "modus": "icacls", "beveiligd": bool(gelukt and dicht),
                "opdracht": opdracht,
                "tekst": (f"De gegevensmap is afgeschermd voor anderen; alleen {gebruiker} "
                          "heeft er nog toegang."
                          if gelukt and dicht else
                          "De rechten konden niet volledig worden afgeschermd.")}
    os.chmod(pad, 0o700)
    modus = stat.S_IMODE(pad.stat().st_mode)
    return {"pad": str(pad), "modus": oct(modus), "beveiligd": (modus & 0o077) == 0,
            "tekst": ("De gegevensmap is afgeschermd voor anderen."
                      if (modus & 0o077) == 0
                      else "De rechten konden niet volledig worden afgeschermd.")}


def _icacls_opdracht(pad: Path, gebruiker: str) -> list[str]:
    """De opdracht die op Windows de erfenis uitzet en alleen de eigen gebruiker toelaat.

    Apart gehouden zodat een test hem kan controleren zonder dit systeem in Windows te
    veranderen: pathlib kiest zijn soort op grond van os.name, dus een pad dat je binnen zo'n
    omzetting aanmaakt, mislukt op een Linux-machine.
    """
    return ["icacls", str(pad), "/inheritance:r", "/grant:r", f"{gebruiker}:(OI)(CI)F"]


def _rechten_zijn_dicht(tekst: str) -> bool:
    """Zolang een groep als Iedereen of Gebruikers er nog bij kan, is de map niet dicht.

    Administrators laat de functie met rust: die naam bevat de reeks 'Users' niet, dus dat
    geeft geen valse treffer.
    """
    return not any(naam in tekst for naam in ("Everyone", "Iedereen", "BUILTIN\\Users"))


def map_is_beveiligd(pad: str | Path, *, runner=subprocess.run) -> bool:
    """96 — Is deze map voor anderen afgeschermd?

    Op Windows wordt dat nagevraagd bij ``icacls``: zolang er nog een groep als
    Iedereen of Gebruikers bij kan, is de map niet dicht.
    """
    pad = Path(pad)
    if not pad.is_dir():
        return False
    if os.name == "nt":
        uit = runner(["icacls", str(pad)], capture_output=True, text=True)
        if getattr(uit, "returncode", 1) != 0:
            return False
        tekst = (getattr(uit, "stdout", "") or "") + (getattr(uit, "stderr", "") or "")
        return _rechten_zijn_dicht(tekst)
    return (stat.S_IMODE(pad.stat().st_mode) & 0o077) == 0


# --------------------------------------------------------------------------
# 97: back-up van accounts
# --------------------------------------------------------------------------

def maak_accountbackup(bron: str | Path, kluis: str | Path, *,
                       nu: datetime | None = None) -> dict:
    """97 — Zet accounts (en rechten) veilig opzij met een controlesom erbij.

    Er wordt een tijdgestempelde kopie gemaakt in de kluis; de SHA-256 van de
    kopie wordt teruggegeven zodat je later kunt nagaan dat er niets veranderd is.
    """
    bron = Path(bron)
    if not bron.is_file():
        raise FileNotFoundError(f"Geen accountsbestand om te beveiligen: {bron}")
    kluis = Path(kluis)
    kluis.mkdir(parents=True, exist_ok=True)
    stempel = _moment(nu).strftime("%Y%m%d-%H%M%S")
    doel = kluis / f"{bron.stem}-{stempel}.json"
    shutil.copy2(bron, doel)
    gegevens = doel.read_bytes()
    return {"bron": str(bron), "doel": str(doel), "bytes": len(gegevens),
            "sha256": hashlib.sha256(gegevens).hexdigest(),
            "moment": _moment(nu).isoformat(timespec="seconds")}


def herstel_accountbackup(backup: str | Path, doel: str | Path, *,
                          verwachte_sha256: str | None = None) -> dict:
    """97 — Zet een bewaarde accountsback-up terug, na controle van de controlesom.

    Zonder kloppende controlesom wordt er niets overschreven: dan zou je een
    beschadigde of gewijzigde kopie terugzetten.
    """
    backup = Path(backup)
    if not backup.is_file():
        raise FileNotFoundError(f"Geen back-up om terug te zetten: {backup}")
    gegevens = backup.read_bytes()
    digest = hashlib.sha256(gegevens).hexdigest()
    if verwachte_sha256 and digest != verwachte_sha256:
        raise ValueError("De controlesom van de back-up klopt niet; niets teruggezet.")
    doel = Path(doel)
    doel.parent.mkdir(parents=True, exist_ok=True)
    shutil.copy2(backup, doel)
    return {"backup": str(backup), "doel": str(doel), "sha256": digest,
            "bytes": len(gegevens), "teruggezet": True}


# --------------------------------------------------------------------------
# 98: noodtoegang
# --------------------------------------------------------------------------

def genereer_noodtoegang(pad: str | Path, *, nu: datetime | None = None) -> dict:
    """98 — Maak een noodtoegangsleutel voor als de beheerder uitvalt.

    De sleutel zelf wordt één keer teruggegeven en daarna alleen als verifier
    bewaard; raak hem kwijt en er moet een nieuwe worden gemaakt.
    """
    sleutel = secrets.token_urlsafe(NOODSLEUTEL_BYTES)
    pad = Path(pad)
    _schrijf_json(pad, {"aangemaakt": _moment(nu).isoformat(timespec="seconds"),
                        "hash": _hash(sleutel)})
    return {"sleutel": sleutel, "pad": str(pad),
            "aangemaakt": _moment(nu).isoformat(timespec="seconds")}


def toets_noodtoegang(pad: str | Path, sleutel: str) -> bool:
    """98 — Klopt deze noodtoegangsleutel bij wat er bewaard is?"""
    pad = Path(pad)
    if not pad.is_file():
        return False
    gegevens = _lees_json(pad, {})
    opgeslagen = gegevens.get("hash")
    return bool(opgeslagen) and _verifieer(opgeslagen, sleutel)


# --------------------------------------------------------------------------
# 100: rolgeschiedenis
# --------------------------------------------------------------------------

class Rolgeschiedenis:
    """100 — Wie iemands rol heeft gewijzigd, en wanneer.

    Elke wijziging wordt als JSON-regel bijgeschreven. De functie
    `rolgeschiedenis` hieronder leest daarnaast ook het bestaande logboek van
    `accounts.py`, zodat je niet twee waarheden hebt.
    """

    def __init__(self, pad: str | Path):
        self.pad = Path(pad)

    def noteer(self, gebruiker: str, van: str, naar: str, *, wie: str,
               nu: datetime | None = None) -> dict:
        """Leg één rolwijziging vast."""
        regel = {"wanneer": _moment(nu).isoformat(timespec="seconds"),
                 "gebruiker": str(gebruiker).strip(), "van": str(van).strip(),
                 "naar": str(naar).strip(), "wie": str(wie).strip()}
        self.pad.parent.mkdir(parents=True, exist_ok=True)
        with self.pad.open("a", encoding="utf-8") as uit:
            uit.write(json.dumps(regel, ensure_ascii=False) + "\n")
        return regel

    def regels(self, gebruiker: str | None = None) -> list[dict]:
        if not self.pad.is_file():
            return []
        uit = []
        for regel in self.pad.read_text(encoding="utf-8").splitlines():
            if not regel.strip():
                continue
            try:
                gegeven = json.loads(regel)
            except json.JSONDecodeError:
                continue
            if gebruiker is None or gegeven.get("gebruiker") == gebruiker:
                uit.append(gegeven)
        return uit


def rolgeschiedenis(logregels: list[dict], *, gebruiker: str | None = None) -> list[dict]:
    """100 — Haal de rolwijzigingen uit het logboek van `accounts.py`.

    Regels met de actie 'rol wijzigen' hebben een doel als 'Naam → rol'. De
    functie zet dat om naar wie, welke gebruiker, de nieuwe rol en het moment.
    """
    uit = []
    for regel in logregels:
        if regel.get("action") != "rol wijzigen":
            continue
        doel = str(regel.get("target", ""))
        naam, _, naar = doel.partition("→")
        naam, naar = naam.strip(), naar.strip()
        if gebruiker is not None and naam != gebruiker:
            continue
        uit.append({"wie": regel.get("actor", ""), "gebruiker": naam, "naar": naar,
                    "wanneer": str(regel.get("utc", ""))[:19]})
    return uit


# --------------------------------------------------------------------------
# Overzicht
# --------------------------------------------------------------------------

def beschrijf() -> str:
    """Een leesbare tabel van deze groep voor op de opdrachtregel."""
    regels = ["Accounts, sleutels en beveiliging (250-boek 87-103)", ""]
    regels.append(f"{'NR':<5}{'OPTIE':<34}FUNCTIE")
    for nummer, titel, functie in OPTIES:
        regels.append(f"{nummer:<5}{titel:<34}{functie}")
    regels += ["",
               f"Pincode van een sleutelhanger: {PIN_LENGTE} cijfers, "
               f"geblokkeerd na {PIN_POGINGEN} pogingen",
               f"Sessie- en vergrendelingstime-out: {SESSIE_TIMEOUT_MINUTEN} minuten",
               "Werkstanden in het register: " + ", ".join(MACHINE_RECHTEN) if MACHINE_RECHTEN else ""]
    return "\n".join(regels)
