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

INGEST_START = "ingest.start"
VERIFY_RUN = "verify.run"
DOCUMENTS_OPEN = "documents.open"
ONEDRIVE_UPLOAD = "onedrive.upload"
ONEDRIVE_CONFIGURE = "onedrive.configure"
SETTINGS_MANAGE = "settings.manage"
USERS_MANAGE = "users.manage"
AUDIT_VIEW = "audit.view"

# Rechten per rol. De beheerder heeft bewust alles.
ROLES: dict[str, dict] = {
    "beheerder": {
        "label": "Beheerder",
        "description": "Alle instellingen, gebruikers en rechten.",
        "capabilities": frozenset({
            INGEST_START, VERIFY_RUN, DOCUMENTS_OPEN, ONEDRIVE_UPLOAD,
            ONEDRIVE_CONFIGURE, SETTINGS_MANAGE, USERS_MANAGE, AUDIT_VIEW,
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
    "documents": DOCUMENTS_OPEN,
    "settings": SETTINGS_MANAGE,
    "users": USERS_MANAGE,
    "audit": AUDIT_VIEW,
}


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


def allowed_views(role: str) -> tuple[str, ...]:
    """De schermen die deze rol mag openen, in vaste volgorde."""
    return tuple(view for view, capability in VIEW_CAPABILITIES.items()
                 if capability is None or can(role, capability))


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
            "active": user.get("active", True),
            "must_change_password": user.get("must_change_password", False),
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
        self.data["audit"].append({
            "utc": utc_now().isoformat(timespec="seconds"),
            "actor": actor,
            "action": action,
            "target": target,
            "result": result,
        })

    # ---------- rechten ----------

    def _require_admin(self, actor: dict | None, action: str) -> None:
        if actor is None:
            if self.needs_setup:
                return
            raise PermissionError("Alleen een beheerder mag dit doen.")
        if actor.get("role") != "beheerder":
            self._log(actor.get("display_name", "?"), action, result="geweigerd")
            raise PermissionError("Alleen een beheerder mag dit doen.")

    # ---------- gebruikers beheren ----------

    def create_user(self, display_name: str, role: str, password: str, *,
                    actor: dict | None = None, must_change_password: bool = False) -> dict:
        self._require_admin(actor, "gebruiker aanmaken")
        name = display_name.strip()
        if not name:
            raise ValueError("Vul een naam in.")
        if role not in ROLES:
            raise ValueError(f"Onbekende rol: {role}")
        if any(user["display_name"].casefold() == name.casefold() for user in self.data["users"]):
            raise ValueError("Er bestaat al een gebruiker met deze naam.")
        user = {
            "id": secrets.token_hex(6),
            "display_name": name,
            "role": role,
            "password": hash_password(password),
            "active": True,
            "must_change_password": must_change_password,
            "failed_attempts": 0,
            "locked_until": None,
            "created_utc": utc_now().isoformat(timespec="seconds"),
        }
        self.data["users"].append(user)
        self._log(actor["display_name"] if actor else name, "gebruiker aanmaken", f"{name} ({role})")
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

    def set_active(self, user_id: str, active: bool, *, actor: dict) -> dict:
        self._require_admin(actor, "account aan- of uitzetten")
        user = self.find(user_id)
        if not active and user["role"] == "beheerder" and self._active_admins() == 1:
            raise ValueError("Er moet minimaal één actieve beheerder blijven.")
        user["active"] = bool(active)
        user["locked_until"] = None
        user["failed_attempts"] = 0
        self._log(actor["display_name"], "account aan- of uitzetten",
                  f"{user['display_name']} → {'aan' if active else 'uit'}")
        self.save()
        return self.public(user)

    def reset_password(self, user_id: str, password: str, *, actor: dict,
                       must_change_password: bool = True) -> dict:
        self._require_admin(actor, "wachtwoord opnieuw instellen")
        user = self.find(user_id)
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
        self.save()
        return self.public(user)

    def setup_admin(self, display_name: str, password: str) -> dict:
        """Eerste keer: alleen dit is toegestaan, en alleen zolang er geen beheerder is."""
        if not self.needs_setup:
            raise PermissionError("Er is al een beheerder; maak nieuwe accounts aan via Gebruikers.")
        return self.create_user(display_name, "beheerder", password, actor=None)
