"""Lokale accounts, rollen en rechten voor Werdens Media Media Ingest.

Alles gebeurt lokaal op de machine: geen server, geen account-aanvraag, geen
wachtwoorden in platte tekst. Een wachtwoord wordt opgeslagen als
PBKDF2-HMAC-SHA256 met een eigen salt per gebruiker.
"""
from __future__ import annotations

import hashlib
import hmac
import json
import os
import secrets
from datetime import datetime, timedelta, timezone
from pathlib import Path

ALGORITHM = "pbkdf2_sha256"
ITERATIONS = 260_000
MAX_ATTEMPTS = 5
LOCK_MINUTES = 5
STORE_NAME = "accounts.json"

# Wachtwoordbeleid: na deze tijd moet een wachtwoord vervangen worden, en de
# laatste zoveel wachtwoorden mogen niet opnieuw gekozen worden.
WACHTWOORD_MAX_DAGEN = 365
WACHTWOORD_HERGEBRUIK = 5

# Velden die in het zegel van een logregel meegaan. Verandert hier iets, dan
# klopt de ketting van oudere regels niet meer; daarom staat de lijst los.
ZEGELVELDEN = ("nummer", "utc", "actor", "action", "target", "result", "vorige")

INGEST_START = "ingest.start"
VERIFY_RUN = "verify.run"
DOCUMENTS_OPEN = "documents.open"
ONEDRIVE_UPLOAD = "onedrive.upload"
ONEDRIVE_CONFIGURE = "onedrive.configure"
SETTINGS_MANAGE = "settings.manage"
USERS_MANAGE = "users.manage"
AUDIT_VIEW = "audit.view"

#: Het recht om het doel (de website) en de gedeelde sleutel van deze koffer te zetten. Dat is
#: de plek waarnaar de koffer praat; alleen een beheerder hoort te bepalen waar dat naartoe gaat.
KOFFER_DOEL = "koffer_doel"

# Rechten per rol. De beheerder heeft bewust alles.
ROLES: dict[str, dict] = {
    "beheerder": {
        "label": "Beheerder",
        "description": "Alle instellingen, gebruikers en rechten.",
        "capabilities": frozenset({
            INGEST_START, VERIFY_RUN, DOCUMENTS_OPEN, ONEDRIVE_UPLOAD,
            ONEDRIVE_CONFIGURE, SETTINGS_MANAGE, USERS_MANAGE, AUDIT_VIEW, KOFFER_DOEL,
        }),
    },
    "operator": {
        "label": "Operator",
        "description": "Kaarten innemen, kopieën controleren en uploaden naar OneDrive.",
        "capabilities": frozenset({INGEST_START, VERIFY_RUN, DOCUMENTS_OPEN, ONEDRIVE_UPLOAD}),
    },
    "controleur": {
        "label": "Controleur",
        "description": "Bestaande kopieën controleren; geen ingest en geen instellingen.",
        "capabilities": frozenset({VERIFY_RUN, DOCUMENTS_OPEN}),
    },
    "kijker": {
        "label": "Kijker",
        "description": "Alleen de documenten en de uitleg lezen.",
        "capabilities": frozenset({DOCUMENTS_OPEN}),
    },
}

# Welk dashboardscherm welke bevoegdheid eist.
VIEW_CAPABILITIES: dict[str, str | None] = {
    "overview": None,
    "ingest": INGEST_START,
    "verify": VERIFY_RUN,
    "onedrive": ONEDRIVE_UPLOAD,
    "koffer": None,
    "documents": DOCUMENTS_OPEN,
    "settings": SETTINGS_MANAGE,
    "users": USERS_MANAGE,
    "audit": AUDIT_VIEW,
}

# De naam van elk scherm zoals het in de navigatie staat. Een werkruimte die
# dezelfde soort heeft als een scherm opent dat scherm, maar met een eigen naam.
WERKRUIMTE_LABELS: dict[str, str] = {
    "overview": "Overzicht",
    "ingest": "Nieuwe ingest",
    "verify": "Kopie controleren",
    "onedrive": "OneDrive",
    "koffer": "Koffers",
    "documents": "Documenten",
    "settings": "Instellingen",
    "users": "Gebruikers",
    "audit": "Logboek",
}


def werkruimte_capability(soort: str) -> str | None:
    """De bevoegdheid die bij deze soort werkruimte hoort (None = iedereen)."""
    return VIEW_CAPABILITIES.get(soort, USERS_MANAGE)


def _kolom(waarde: str, breedte: int) -> str:
    """Een kolomwaarde op maat knippen; afgekapte tekst laat zien dat er meer is."""
    waarde = str(waarde)
    if len(waarde) <= breedte:
        return f"{waarde:<{breedte}}"
    return f"{waarde[:breedte - 1]}…"


def werkruimte_tabel(store, *, met_samenvatting: bool = True) -> list[str]:
    """De werkruimtes als leesbare regels: naam, soort, rollen en mappen.

    Staat los van het venster, zodat dezelfde uitvoer ook op de opdrachtregel en
    in een proefrun te zien is zonder tkinter. Zonder samenvatting blijft de tabel
    zelf over — dat is wat het scherm toont.
    """
    regels = [f"{'NAAM':<26}{'SOORT':<14}{'ROLLEN':<52}MAPPEN"]
    ruimtes = store.werkruimtes()
    for ruimte in ruimtes:
        mappen = ""
        if ruimte.get("bron") or ruimte.get("bestemming"):
            mappen = f"{ruimte.get('bron') or '—'} → {ruimte.get('bestemming') or '—'}"
        regels.append(f"{_kolom(ruimte['naam'], 26)}{_kolom(ruimte['soort'], 14)}"
                      f"{_kolom(', '.join(ruimte.get('rollen', [])), 52)}{mappen}")
    if not met_samenvatting:
        return regels
    regels.append("")
    regels.append(f"{len(ruimtes)} werkruimte(s)")
    for rol in sorted({rol for ruimte in ruimtes for rol in ruimte.get("rollen", [])}):
        namen = [ruimte["naam"] for ruimte in store.werkruimtes_voor(rol)]
        regels.append(f"{rol}: {len(namen)} werkruimte(s) — {', '.join(namen) if namen else 'geen'}")
    return regels


def standaard_werkruimtes() -> list[dict]:
    """De werkruimtes die elke installatie heeft: één per scherm, bij de rollen die het mogen."""
    uit = []
    for scherm, label in WERKRUIMTE_LABELS.items():
        bevoegdheid = werkruimte_capability(scherm)
        rollen = [rol for rol in ROLES if bevoegdheid is None or can(rol, bevoegdheid)]
        uit.append({"id": f"std-{scherm}", "naam": label, "soort": scherm, "bron": "",
                    "bestemming": "", "rollen": rollen, "standaard": True})
    return uit


class AuthError(Exception):
    """Mislukte aanmelding of geblokkeerde gebruiker."""


def utc_now() -> datetime:
    return datetime.now(timezone.utc)


def app_data_dir(env: dict | None = None) -> Path:
    """Map voor accounts, instellingen en de uploadwachtrij (nooit in de repo)."""
    env = os.environ if env is None else env
    override = env.get("WERDENS_MEDIA_DATA_DIR")
    if override:
        return Path(override).expanduser()
    if os.name == "nt":
        base = env.get("LOCALAPPDATA") or str(Path.home() / "AppData" / "Local")
        return Path(base) / "WerdensMediaMediaIngest"
    return Path.home() / ".local" / "share" / "werdens-media-ingest"


def hash_password(password: str, *, salt: bytes | None = None, iterations: int = ITERATIONS) -> str:
    if not password or len(password) < 8:
        raise ValueError("Kies een wachtwoord van minimaal 8 tekens.")
    salt = salt or secrets.token_bytes(16)
    digest = hashlib.pbkdf2_hmac("sha256", password.encode("utf-8"), salt, iterations)
    return f"{ALGORITHM}${iterations}${salt.hex()}${digest.hex()}"


def check_password(stored: str, password: str) -> bool:
    try:
        algorithm, iterations, salt_hex, digest_hex = stored.split("$")
        if algorithm != ALGORITHM:
            return False
        digest = hashlib.pbkdf2_hmac("sha256", password.encode("utf-8"),
                                     bytes.fromhex(salt_hex), int(iterations))
    except (ValueError, AttributeError):
        return False
    return hmac.compare_digest(digest.hex(), digest_hex)


def can(role: str, capability: str) -> bool:
    return capability in ROLES.get(role, {}).get("capabilities", frozenset())


def role_label(role: str) -> str:
    return ROLES.get(role, {}).get("label", role)


def _functietitel_controleren(naam: str) -> str:
    """Een functietitel uit de naslag, of leeg. Een onbekende titel is een fout.

    De titels staan in ``naslag.ROLLEN`` (500-boek 81–100). Ze zeggen iets over wie iemand is op
    de set, naast de rol die hij in het dashboard heeft; een verkeerd gespelde titel zou later in
    een leveringslijst opduiken en daarom weigeren we hem in plaats van hem stil op te slaan.
    """
    titel = (naam or "").strip()
    if not titel:
        return ""
    from naslag.naslag import NaslagError, rol

    try:
        return rol(titel).naam
    except NaslagError as fout:
        raise ValueError(str(fout)) from fout


def allowed_views(role: str) -> tuple[str, ...]:
    """De schermen die deze rol mag openen, in vaste volgorde."""
    return tuple(view for view, capability in VIEW_CAPABILITIES.items()
                 if capability is None or can(role, capability))


def wachtwoord_verlopen(user: dict, *, nu: datetime | None = None,
                        max_dagen: int = WACHTWOORD_MAX_DAGEN) -> bool:
    """Is het wachtwoord van deze gebruiker ouder dan de toegestane leeftijd?"""
    if max_dagen <= 0:
        return False
    gewijzigd_op = user.get("password_changed_at")
    if not gewijzigd_op:
        return False
    moment = nu or utc_now()
    try:
        gewijzigd = datetime.fromisoformat(str(gewijzigd_op))
    except ValueError:
        return False
    if gewijzigd.tzinfo is None:
        gewijzigd = gewijzigd.replace(tzinfo=timezone.utc)
    return (moment - gewijzigd) > timedelta(days=max_dagen)


def _zegel(regel: dict) -> str:
    """Zegel van een logregel: SHA-256 over de vaste velden plus het zegel ervoor.

    Omdat elke regel zijn eigen plaatsnummer en het zegel van de vorige regel
    meeneemt, is achteraf iets aanpassen, tussenvoegen of weghalen altijd
    zichtbaar: ``controleer_verzegeling`` loopt de ketting na.
    """
    velden = {naam: regel.get(naam, "") for naam in ZEGELVELDEN}
    tekst = json.dumps(velden, ensure_ascii=False, sort_keys=True, separators=(",", ":"))
    return hashlib.sha256(tekst.encode("utf-8")).hexdigest()


class AccountsStore:
    """Beheert gebruikers, rechten en het controlelogboek op schijf."""

    def __init__(self, path: str | Path):
        self.path = Path(path)
        self.data: dict = {"version": 1, "users": [], "audit": []}

    # ---------- laden en opslaan ----------

    @classmethod
    def load(cls, path: str | Path) -> "AccountsStore":
        store = cls(path)
        if store.path.is_file():
            store.data = json.loads(store.path.read_text(encoding="utf-8"))
            store.data.setdefault("users", [])
            store.data.setdefault("audit", [])
            store.data.setdefault("werkruimtes", standaard_werkruimtes())
        return store

    def save(self) -> None:
        self.path.parent.mkdir(parents=True, exist_ok=True)
        payload = json.dumps(self.data, ensure_ascii=False, indent=2)
        temporary = self.path.with_suffix(".tmp")
        temporary.write_text(payload, encoding="utf-8")
        temporary.replace(self.path)

    # ---------- lezen ----------

    @property
    def needs_setup(self) -> bool:
        return not any(user["role"] == "beheerder" and user.get("active", True)
                       for user in self.data["users"])

    def users(self, include_inactive: bool = True) -> list[dict]:
        return [user for user in self.data["users"] if include_inactive or user.get("active", True)]

    def selectable(self) -> list[dict]:
        """Gebruikers die op het aanmeldscherm mogen verschijnen."""
        return [self.public(user) for user in self.users(include_inactive=False)]

    def find(self, user_id: str) -> dict:
        for user in self.data["users"]:
            if user["id"] == user_id:
                return user
        raise KeyError(f"Onbekende gebruiker: {user_id}")

    @staticmethod
    def public(user: dict) -> dict:
        return {
            "id": user["id"],
            "display_name": user["display_name"],
            "role": user["role"],
            "role_label": role_label(user["role"]),
            "functietitel": user.get("functietitel", ""),
            "active": user.get("active", True),
            "must_change_password": user.get("must_change_password", False),
            "reserve": bool(user.get("reserve", False)),
            "password_changed_at": user.get("password_changed_at", ""),
            "password_expired": wachtwoord_verlopen(user),
        }

    def audit_log(self) -> list[dict]:
        return list(self.data["audit"])

    def audit_filtered(self, *, actor: str = "", action: str = "", target: str = "",
                       vanaf: str = "", tot: str = "", limit: int | None = None) -> list[dict]:
        """Zoek in het logboek op gebruiker, actie, doel en datum.

        De filters zijn stukjes tekst en worden zonder verschil in hoofdletters
        vergeleken; ``vanaf`` en ``tot`` zijn datums als JJJJ-MM-DD en werken op
        de UTC-tijd van de regel. Zonder filters komt het hele logboek terug, met
        ``limit`` alleen de laatste regels.
        """
        regels = self.audit_log()
        if actor:
            regels = [r for r in regels if actor.lower() in str(r.get("actor", "")).lower()]
        if action:
            regels = [r for r in regels if action.lower() in str(r.get("action", "")).lower()]
        if target:
            regels = [r for r in regels if target.lower() in str(r.get("target", "")).lower()]
        if vanaf:
            regels = [r for r in regels if str(r.get("utc", ""))[:10] >= vanaf]
        if tot:
            regels = [r for r in regels if str(r.get("utc", ""))[:10] <= tot]
        if limit is not None and limit >= 0:
            regels = regels[-limit:]
        return regels

    def _log(self, actor: str, action: str, target: str = "", result: str = "ok") -> None:
        vorige = self._laatste_zegel()
        regel = {
            "nummer": len(self.data["audit"]) + 1,
            "utc": utc_now().isoformat(timespec="seconds"),
            "actor": actor,
            "action": action,
            "target": target,
            "result": result,
            "vorige": vorige,
        }
        regel["zegel"] = _zegel(regel)
        self.data["audit"].append(regel)

    def _laatste_zegel(self) -> str:
        """Het zegel van de laatste regel; een lege regel zonder zegel stopt de ketting."""
        for regel in reversed(self.data["audit"]):
            if regel.get("zegel"):
                return regel["zegel"]
        return ""

    def controleer_verzegeling(self) -> dict:
        """Loop de ketting van zegels na en meld de eerste regel die niet klopt.

        Regels van vóór deze versie hebben nog geen zegel; die worden geteld en
        overgeslagen in plaats van als vervalsing opgevoerd.
        """
        vorige = ""
        aantal = len(self.data["audit"])
        ongezegeld = 0
        for nummer, regel in enumerate(self.data["audit"], start=1):
            if not regel.get("zegel"):
                ongezegeld += 1
                continue
            if regel.get("nummer", nummer) != nummer:
                return {"ok": False, "regel": nummer, "aantal": aantal, "ongezegeld": ongezegeld,
                        "reden": "de ketting is verbroken: er ontbreekt een regel of er is iets tussen gezet"}
            if regel.get("vorige", "") != vorige:
                return {"ok": False, "regel": nummer, "aantal": aantal, "ongezegeld": ongezegeld,
                        "reden": "de ketting is verbroken: deze regel verwijst niet naar zijn voorganger"}
            if regel["zegel"] != _zegel(regel):
                return {"ok": False, "regel": nummer, "aantal": aantal, "ongezegeld": ongezegeld,
                        "reden": "de inhoud van deze regel is gewijzigd sinds hij is geschreven"}
            vorige = regel["zegel"]
        return {"ok": True, "aantal": aantal, "ongezegeld": ongezegeld,
                "verzegeld": aantal - ongezegeld, "laatste": vorige}

    # ---------- rechten ----------

    def _require_admin(self, actor: dict | None, action: str) -> None:
        if actor is None:
            if self.needs_setup:
                return
            raise PermissionError("Alleen een beheerder mag dit doen.")
        if actor.get("role") != "beheerder":
            self._log(actor.get("display_name", "?"), action, result="geweigerd")
            raise PermissionError("Alleen een beheerder mag dit doen.")

    # ---------- werkruimtes ----------

    def werkruimtes(self) -> list[dict]:
        """Alle werkruimtes; een installatie zonder opgeslagen lijst krijgt de standaardlijst."""
        if not self.data.get("werkruimtes"):
            self.data["werkruimtes"] = standaard_werkruimtes()
        return self.data["werkruimtes"]

    def werkruimte(self, werkruimte_id: str) -> dict:
        for ruimte in self.werkruimtes():
            if ruimte["id"] == werkruimte_id:
                return ruimte
        raise KeyError(f"Onbekende werkruimte: {werkruimte_id}")

    def werkruimtes_voor(self, rol: str) -> list[dict]:
        """De werkruimtes van deze rol: toegewezen én binnen zijn bevoegdheden.

        Een werkruimte kan een scherm dus weghalen of hernoemen, maar nooit meer
        geven dan de rol sowieso mag: de bevoegdheid van het scherm blijft leidend.
        """
        uit = []
        for ruimte in self.werkruimtes():
            if rol not in ruimte.get("rollen", []):
                continue
            bevoegdheid = werkruimte_capability(ruimte.get("soort", ""))
            if bevoegdheid is not None and not can(rol, bevoegdheid):
                continue
            uit.append(dict(ruimte))
        return uit

    def werkruimte_toevoegen(self, naam: str, soort: str, *, bron: str = "", bestemming: str = "",
                             rollen: list[str] | tuple[str, ...] = (), actor: dict | None = None) -> dict:
        """Een eigen werkruimte toevoegen, met de rollen die hem mogen gebruiken."""
        self._require_admin(actor, "werkruimte toevoegen")
        naam = str(naam).strip()
        if not naam:
            raise ValueError("Geef de werkruimte een naam.")
        if soort not in WERKRUIMTE_LABELS:
            raise ValueError(f"Onbekende soort werkruimte: {soort}")
        if any(ruimte["naam"].casefold() == naam.casefold() for ruimte in self.werkruimtes()):
            raise ValueError("Er bestaat al een werkruimte met deze naam.")
        bevoegdheid = werkruimte_capability(soort)
        gekozen: list[str] = []
        for rol in dict.fromkeys(str(rol) for rol in rollen):
            if rol not in ROLES:
                raise ValueError(f"Onbekende rol: {rol}")
            if bevoegdheid is not None and not can(rol, bevoegdheid):
                raise ValueError(
                    f"De rol {role_label(rol)} mag geen werkruimte van de soort "
                    f"{WERKRUIMTE_LABELS[soort]} hebben: die rol mist het recht dat daarbij hoort.")
            gekozen.append(rol)
        ruimte = {
            "id": f"eigen-{secrets.token_hex(4)}",
            "naam": naam,
            "soort": soort,
            "bron": str(bron).strip(),
            "bestemming": str(bestemming).strip(),
            "rollen": gekozen,
            "standaard": False,
        }
        self.werkruimtes().append(ruimte)
        self._log(actor["display_name"] if actor else "?", "werkruimte toevoegen",
                  f"{naam} ({WERKRUIMTE_LABELS[soort]}) voor {', '.join(gekozen) or 'geen rol'}")
        self.save()
        return dict(ruimte)

    def werkruimte_rollen(self, werkruimte_id: str, rollen: list[str] | tuple[str, ...], *,
                          actor: dict) -> dict:
        """Vastleggen welke rollen deze werkruimte mogen gebruiken."""
        self._require_admin(actor, "werkruimte-rollen wijzigen")
        ruimte = self.werkruimte(werkruimte_id)
        bevoegdheid = werkruimte_capability(ruimte.get("soort", ""))
        nieuwe: list[str] = []
        for rol in dict.fromkeys(str(rol) for rol in rollen):
            if rol not in ROLES:
                raise ValueError(f"Onbekende rol: {rol}")
            if bevoegdheid is not None and not can(rol, bevoegdheid):
                raise ValueError(
                    f"De rol {role_label(rol)} mag geen werkruimte van de soort "
                    f"{ruimte.get('soort')} hebben: die rol mist het recht dat daarbij hoort.")
            nieuwe.append(rol)
        ruimte["rollen"] = nieuwe
        self._log(actor["display_name"], "werkruimte-rollen wijzigen",
                  f"{ruimte['naam']} → {', '.join(nieuwe) or 'geen rol'}")
        self.save()
        return dict(ruimte)

    def werkruimte_verwijderen(self, werkruimte_id: str, *, actor: dict) -> dict:
        self._require_admin(actor, "werkruimte verwijderen")
        ruimte = self.werkruimte(werkruimte_id)
        self.data["werkruimtes"] = [r for r in self.werkruimtes() if r["id"] != werkruimte_id]
        self._log(actor["display_name"], "werkruimte verwijderen", ruimte["naam"])
        self.save()
        return dict(ruimte)

    def paden_toegestaan(self, rol: str) -> list[tuple[str, str]]:
        """De bron- en bestemmingsmappen die deze rol via zijn werkruimtes meekrijgt."""
        return [(ruimte.get("bron", ""), ruimte.get("bestemming", ""))
                for ruimte in self.werkruimtes_voor(rol)
                if ruimte.get("bron") or ruimte.get("bestemming")]

    def mag_pad(self, rol: str, pad: str) -> bool:
        """Mag deze rol in deze map werken?

        Zonder werkruimtes met mappen is er geen beperking (een installatie die de
        standaardlijst gebruikt merkt hier niets van). Zodra één werkruimte van de
        rol een bron- of bestemmingsmap heeft, moet het pad binnen die mappen vallen.
        """
        toegestaan = self.paden_toegestaan(rol)
        if not toegestaan:
            return True

        def schoon(waarde: str) -> str:
            return str(waarde).replace("/", "\\").rstrip("\\").casefold()

        doel = schoon(pad)
        if not doel:
            return False
        for bron, bestemming in toegestaan:
            for waarde in (bron, bestemming):
                waarde = schoon(waarde)
                if waarde and (doel == waarde or doel.startswith(waarde + "\\")):
                    return True
        return False

    # ---------- gebruikers beheren ----------

    def create_user(self, display_name: str, role: str, password: str, *,
                    actor: dict | None = None, must_change_password: bool = False,
                    functietitel: str = "") -> dict:
        self._require_admin(actor, "gebruiker aanmaken")
        name = display_name.strip()
        if not name:
            raise ValueError("Vul een naam in.")
        if role not in ROLES:
            raise ValueError(f"Onbekende rol: {role}")
        if any(user["display_name"].casefold() == name.casefold() for user in self.data["users"]):
            raise ValueError("Er bestaat al een gebruiker met deze naam.")
        titel = _functietitel_controleren(functietitel)
        user = {
            "id": secrets.token_hex(6),
            "display_name": name,
            "role": role,
            "functietitel": titel,
            "password": hash_password(password),
            "active": True,
            "must_change_password": must_change_password,
            "failed_attempts": 0,
            "locked_until": None,
            "created_utc": utc_now().isoformat(timespec="seconds"),
            "password_changed_at": utc_now().isoformat(timespec="seconds"),
            "password_history": [],
        }
        self.data["users"].append(user)
        self._log(actor["display_name"] if actor else name, "gebruiker aanmaken",
                  f"{name} ({role})" + (f" als {titel}" if titel else ""))
        self.save()
        return self.public(user)

    def set_role(self, user_id: str, role: str, *, actor: dict) -> dict:
        self._require_admin(actor, "rol wijzigen")
        if role not in ROLES:
            raise ValueError(f"Onbekende rol: {role}")
        user = self.find(user_id)
        if user["role"] == "beheerder" and role != "beheerder" and self._active_admins() == 1:
            raise ValueError("Er moet minimaal één actieve beheerder blijven.")
        user["role"] = role
        self._log(actor["display_name"], "rol wijzigen", f"{user['display_name']} → {role}")
        self.save()
        return self.public(user)

    def set_functietitel(self, user_id: str, naam: str, *, actor: dict) -> dict:
        """De functietitel van een gebruiker zetten; leeg mag (dan is er geen titel).

        De titel is niet hetzelfde als de rol: hij staat op de leveringslijst en in het
        logboek, terwijl de rol bepaalt wat iemand in het dashboard mag.
        """
        self._require_admin(actor, "functietitel wijzigen")
        user = self.find(user_id)
        titel = _functietitel_controleren(naam)
        user["functietitel"] = titel
        self._log(actor["display_name"], "functietitel wijzigen",
                  f"{user['display_name']} → {titel or 'geen'}")
        self.save()
        return self.public(user)

    def set_active(self, user_id: str, active: bool, *, actor: dict) -> dict:
        self._require_admin(actor, "account aan- of uitzetten")
        user = self.find(user_id)
        if not active and user["role"] == "beheerder" and self._active_admins() == 1:
            raise ValueError("Er moet minimaal één actieve beheerder blijven.")
        if not active and user.get("reserve"):
            raise ValueError("Dit is de reservebeheerder. Wijs eerst iemand anders als reserve aan.")
        user["active"] = bool(active)
        user["locked_until"] = None
        user["failed_attempts"] = 0
        self._log(actor["display_name"], "account aan- of uitzetten",
                  f"{user['display_name']} → {'aan' if active else 'uit'}")
        self.save()
        return self.public(user)

    def _controleer_hergebruik(self, user: dict, wachtwoord: str) -> None:
        """Weiger een wachtwoord dat recent al voor deze gebruiker gold."""
        if WACHTWOORD_HERGEBRUIK <= 0:
            return
        eerder = list(user.get("password_history", []))[-WACHTWOORD_HERGEBRUIK:]
        if user.get("password"):
            eerder.append(user["password"])
        if any(check_password(opgeslagen, wachtwoord) for opgeslagen in eerder):
            raise ValueError(
                f"Dit wachtwoord is de laatste {WACHTWOORD_HERGEBRUIK} keer al gebruikt. "
                "Kies een wachtwoord dat je hier nog niet had.")

    def _bewaar_wachtwoordgeschiedenis(self, user: dict) -> None:
        """Zet het huidige wachtwoord in de geschiedenis voordat het vervangen wordt."""
        geschiedenis = list(user.get("password_history", []))
        if user.get("password"):
            geschiedenis.append(user["password"])
        user["password_history"] = geschiedenis[-max(1, WACHTWOORD_HERGEBRUIK):]
        user["password_changed_at"] = utc_now().isoformat(timespec="seconds")

    # ---------- reservebeheerder ----------

    def reserve_beheerder(self) -> dict | None:
        """De aangewezen reservebeheerder, of niets als die er niet is."""
        for user in self.data["users"]:
            if user.get("reserve") and user.get("active", True) and user["role"] == "beheerder":
                return user
        return None

    def wijs_reserve_aan(self, user_id: str, *, actor: dict | None = None) -> dict:
        """Wijs een reservebeheerder aan die de beheerderstaak kan overnemen."""
        self._require_admin(actor, "reservebeheerder aanwijzen")
        user = self.find(user_id)
        if not user.get("active", True):
            raise ValueError("Deze gebruiker staat uit; zet het account eerst aan.")
        if user["role"] != "beheerder":
            raise ValueError("Een reservebeheerder moet de rol beheerder hebben.")
        huidige = self.reserve_beheerder()
        if huidige and huidige["id"] != user_id:
            huidige["reserve"] = False
        user["reserve"] = True
        self._log(actor["display_name"] if actor else user["display_name"],
                  "reservebeheerder aanwijzen", user["display_name"])
        self.save()
        return self.public(user)

    def haal_reserve_weg(self, *, actor: dict | None = None) -> None:
        """Haal de aanwijzing reservebeheerder weg."""
        self._require_admin(actor, "reservebeheerder weghalen")
        huidige = self.reserve_beheerder()
        if huidige:
            huidige["reserve"] = False
            self._log(actor["display_name"] if actor else "?",
                      "reservebeheerder weghalen", huidige["display_name"])
            self.save()

    def reset_password(self, user_id: str, password: str, *, actor: dict,
                       must_change_password: bool = True, forceer: bool = False) -> dict:
        self._require_admin(actor, "wachtwoord opnieuw instellen")
        user = self.find(user_id)
        if not forceer:
            self._controleer_hergebruik(user, password)
        self._bewaar_wachtwoordgeschiedenis(user)
        user["password"] = hash_password(password)
        user["must_change_password"] = must_change_password
        user["failed_attempts"] = 0
        user["locked_until"] = None
        self._log(actor["display_name"], "wachtwoord opnieuw instellen", user["display_name"])
        self.save()
        return self.public(user)

    def change_own_password(self, user_id: str, current: str, new: str) -> dict:
        user = self.find(user_id)
        if not check_password(user["password"], current):
            self._log(user["display_name"], "eigen wachtwoord wijzigen", result="geweigerd")
            raise AuthError("Het huidige wachtwoord is niet juist.")
        self._controleer_hergebruik(user, new)
        self._bewaar_wachtwoordgeschiedenis(user)
        user["password"] = hash_password(new)
        user["must_change_password"] = False
        self._log(user["display_name"], "eigen wachtwoord wijzigen")
        self.save()
        return self.public(user)

    def unlock(self, user_id: str, *, actor: dict) -> dict:
        self._require_admin(actor, "account ontgrendelen")
        user = self.find(user_id)
        user["failed_attempts"] = 0
        user["locked_until"] = None
        self._log(actor["display_name"], "account ontgrendelen", user["display_name"])
        self.save()
        return self.public(user)

    def delete_user(self, user_id: str, *, actor: dict) -> None:
        self._require_admin(actor, "gebruiker verwijderen")
        user = self.find(user_id)
        if user["role"] == "beheerder" and self._active_admins() == 1:
            raise ValueError("Er moet minimaal één actieve beheerder blijven.")
        if user.get("reserve"):
            raise ValueError("Dit is de reservebeheerder. Wijs eerst iemand anders als reserve aan.")
        self.data["users"] = [item for item in self.data["users"] if item["id"] != user_id]
        self._log(actor["display_name"], "gebruiker verwijderen", user["display_name"])
        self.save()

    def _active_admins(self) -> int:
        return sum(1 for user in self.data["users"]
                   if user["role"] == "beheerder" and user.get("active", True))

    # ---------- aanmelden ----------

    def is_locked(self, user_id: str) -> bool:
        user = self.find(user_id)
        locked_until = user.get("locked_until")
        if not locked_until:
            return False
        return datetime.fromisoformat(locked_until) > utc_now()

    def authenticate(self, user_id: str, password: str) -> dict:
        user = self.find(user_id)
        if not user.get("active", True):
            self._log(user["display_name"], "aanmelden", result="account uit")
            raise AuthError("Dit account staat uit. Vraag de beheerder om hulp.")
        if self.is_locked(user_id):
            minutes = max(1, int((datetime.fromisoformat(user["locked_until"]) - utc_now()).total_seconds() // 60) + 1)
            self._log(user["display_name"], "aanmelden", result="geblokkeerd")
            raise AuthError(f"Te veel mislukte pogingen. Probeer het over {minutes} minuut/minuten opnieuw.")
        if not check_password(user["password"], password):
            user["failed_attempts"] = user.get("failed_attempts", 0) + 1
            remaining = MAX_ATTEMPTS - user["failed_attempts"]
            if user["failed_attempts"] >= MAX_ATTEMPTS:
                user["locked_until"] = (utc_now() + timedelta(minutes=LOCK_MINUTES)).isoformat(timespec="seconds")
                self._log(user["display_name"], "aanmelden", result="geblokkeerd na te veel pogingen")
                self.save()
                raise AuthError(f"Account geblokkeerd na {MAX_ATTEMPTS} mislukte pogingen.")
            self._log(user["display_name"], "aanmelden", result="onjuist wachtwoord")
            self.save()
            raise AuthError(f"Onjuist wachtwoord. Nog {remaining} poging(en).")
        user["failed_attempts"] = 0
        user["locked_until"] = None
        self._log(user["display_name"], "aanmelden")
        if wachtwoord_verlopen(user):
            self._log(user["display_name"], "aanmelden", result="wachtwoord is verlopen")
        self.save()
        return self.public(user)

    def setup_admin(self, display_name: str, password: str) -> dict:
        """Eerste keer: alleen dit is toegestaan, en alleen zolang er geen beheerder is."""
        if not self.needs_setup:
            raise PermissionError("Er is al een beheerder; maak nieuwe accounts aan via Gebruikers.")
        return self.create_user(display_name, "beheerder", password, actor=None)
