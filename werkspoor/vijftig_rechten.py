"""Accounts en rechten: groep D van het 50-boek (opties 25-31).

Dit boek is het eerste optieboek van vijftig; de nummering wijkt af van het
250-boek en het 500-boek. Deze module bouwt de rechtenkant rond het account af,
op wat al in `accounts.py` en `accounts_sleutels.py` staat:

* **Optie 25 — Eigen rollen samenstellen.** De vier vaste rollen in `accounts.py`
  worden hier niet nagedaan: een rol wordt uit losse rechten gebouwd
  (`stel_rol_samen`), eventueel vertrekkend van een bestaande rol, en die rechten
  worden daarna echt getoetst (`rol_mag`). Dit bouwt de optie af die eerder alleen
  uit eigen werkruimtes per rol bestond.
* **Optie 26 — Pincode of kaartlezer.** Een tweede factor naast het wachtwoord.
  De pincode hangt aan een apparaat en wordt als verifier bewaard, met blokkade na
  te veel pogingen; de verifier-helpers komen uit `accounts_sleutels.py`.
* **Optie 27 — Wachtwoordverloop.** Verplicht wijzigen na een instelbaar aantal
  dagen; het oordeel komt uit `accounts.wachtwoord_verlopen`, hier met het aantal
  dagen eromheen.
* **Optie 28 — Tijdgebonden toegang.** Alleen toegang tijdens draaidagen en binnen
  bepaalde uren; het venster zelf wordt getoetst met
  `accounts_sleutels.binnen_tijdvenster`.
* **Optie 29 — Gastaccount voor de klant.** Een account dat uitsluitend mag lezen;
  elke handeling die iets verandert wordt geweigerd.
* **Optie 30 — Productietoewijzing per gebruiker.** Iemand ziet en bedient alleen
  de producties waaraan hij is toegewezen.
* **Optie 31 — Rechten per productie.** Upload wel voor de ene productie en niet
  voor de andere; dit bouwt de optie af die eerder alleen mappen per werkruimte
  afdwong en waarbij het uploadrecht nog rolbreed was.

Alles werkt met de standaardbibliotheek en schrijft uitsluitend in mappen die de
aanroeper zelf aanwijst. Er wordt niets in `accounts.py`, `accounts_sleutels.py`
of een ander bestaand bestand gewijzigd.
"""
from __future__ import annotations

from datetime import datetime, timezone
from pathlib import Path

from applicatie import accounts
from applicatie import accounts_sleutels
#: De opties van deze groep: nummer, titel en de functie of klasse die het werk doet.
OPTIES = (
    (25, "Eigen rollen samenstellen", "stel_rol_samen"),
    (26, "Pincode of kaartlezer", "TweedeFactor.controleer"),
    (27, "Wachtwoordverloop", "verloopcontrole"),
    (28, "Tijdgebonden toegang", "Toegangsrooster.toets"),
    (29, "Gastaccount voor de klant", "maak_gastaccount"),
    (30, "Productietoewijzing per gebruiker", "Productietoewijzing.producties_voor"),
    (31, "Rechten per productie", "Productierechten.mag"),
)

#: Alle bevoegdheden die de software kent, met een leesbare naam erbij.
BEVOEGDHEDEN: dict[str, str] = {
    accounts.INGEST_START: "Kaarten innemen",
    accounts.VERIFY_RUN: "Kopieën controleren",
    accounts.DOCUMENTS_OPEN: "Documenten lezen",
    accounts.ONEDRIVE_UPLOAD: "Naar OneDrive uploaden",
    accounts.ONEDRIVE_CONFIGURE: "OneDrive instellen",
    accounts.SETTINGS_MANAGE: "Instellingen beheren",
    accounts.USERS_MANAGE: "Gebruikers beheren",
    accounts.AUDIT_VIEW: "Logboek bekijken",
}


def _nu_bewust(nu: datetime | None) -> datetime:
    """Het opgegeven moment, of anders nu, altijd met tijdzone erbij.

    Rekenen met een naïef moment naast een bewust moment geeft een fout in plaats
    van een uitkomst; daarom zetten we een kaal moment hier op UTC.
    """
    nu = nu or accounts.utc_now()
    if nu.tzinfo is None:
        nu = nu.replace(tzinfo=timezone.utc)
    return nu


# --------------------------------------------------------------------------
# 25: eigen rollen samenstellen uit losse rechten
# --------------------------------------------------------------------------

def _capabilities(rol) -> frozenset:
    """De bevoegdheden van een rol: een eigen rol (dict) of de naam van een vaste rol."""
    if isinstance(rol, dict):
        return frozenset(rol.get("capabilities", frozenset()))
    basis = accounts.ROLES.get(str(rol), {})
    return frozenset(basis.get("capabilities", frozenset()))


def stel_rol_samen(naam: str, bevoegdheden, *, label: str = "", beschrijving: str = "",
                   basis: str | dict | None = None) -> dict:
    """25 — Bouw een eigen rol uit losse rechten in plaats van de vier vaste rollen.

    `basis` is een bestaande rol (een naam uit `accounts.ROLES` of een eerder
    samengestelde rol) om van te vertrekken; de opgegeven `bevoegdheden` komen
    erbij. Een onbekend recht wordt geweigerd in plaats van stil opgeslagen, zodat
    een typefout niet pas later op de set opvalt.
    """
    naam = str(naam).strip()
    if not naam:
        raise ValueError("Geef de eigen rol een naam.")
    if isinstance(bevoegdheden, str):
        raise ValueError("Geef de rechten als een lijst, niet als één tekst.")
    gekozen = set(_capabilities(basis)) if basis is not None else set()
    for bevoegdheid in bevoegdheden:
        if bevoegdheid not in BEVOEGDHEDEN:
            raise ValueError(f"Onbekend recht: {bevoegdheid}")
        gekozen.add(bevoegdheid)
    return {
        "naam": naam,
        "label": label.strip() or naam,
        "beschrijving": beschrijving.strip(),
        "capabilities": frozenset(gekozen),
        "eigen": True,
    }


def rol_mag(rol, bevoegdheid: str) -> bool:
    """25 — Mag deze rol (eigen of vast) dit recht uitoefenen?"""
    return bevoegdheid in _capabilities(rol)


def rol_beschrijf(rol) -> str:
    """25 — Een leesbare regel met de naam en de rechten van deze rol."""
    caps = sorted(_capabilities(rol), key=lambda c: BEVOEGDHEDEN.get(c, c))
    namen = ", ".join(BEVOEGDHEDEN.get(c, c) for c in caps) or "geen rechten"
    naam = rol["naam"] if isinstance(rol, dict) else accounts.role_label(str(rol))
    return f"{naam}: {namen}"


# --------------------------------------------------------------------------
# 26: pincode of kaartlezer als tweede factor
# --------------------------------------------------------------------------

class TweedeFactor:
    """26 — Een tweede factor naast het wachtwoord, per gebruiker op deze machine.

    De factor is een pincode die aan één apparaat (een sleutelhanger of kaartlezer)
    hangt. Zonder de juiste pincode komt de gebruiker er niet in, ook al klopt het
    wachtwoord. De pincode wordt als verifier bewaard en na te veel pogingen
    geblokkeerd, net als in de sleutelhangerkluis van `accounts_sleutels.py`.
    """

    def __init__(self, pad: str | Path):
        self.pad = Path(pad)

    def _laad(self) -> list[dict]:
        return list(accounts_sleutels._lees_json(self.pad, {"factoren": []}).get("factoren", []))

    def _bewaar(self, factoren: list[dict]) -> None:
        accounts_sleutels._schrijf_json(self.pad, {"factoren": factoren})

    def instellen(self, gebruiker: str, *, apparaat: str = "", pin: str | None = None) -> dict:
        """Zet een tweede factor op; de pincode komt één keer terug en daarna nooit meer."""
        gebruiker = str(gebruiker).strip()
        if not gebruiker:
            raise ValueError("Een tweede factor hoort bij een gebruiker.")
        pincode = pin or accounts_sleutels.maak_pincode()
        if not pincode.isdigit() or len(pincode) < 4:
            raise ValueError("Kies een pincode van minimaal vier cijfers.")
        record = {
            "gebruiker": gebruiker,
            "apparaat": str(apparaat).strip(),
            "pin": accounts_sleutels._hash(pincode),
            "pogingen": 0,
            "ingesteld": datetime.now().isoformat(timespec="seconds"),
        }
        # Per gebruiker geldt één factor: een nieuwe vervangt de oude.
        factoren = [f for f in self._laad() if f["gebruiker"] != gebruiker]
        factoren.append(record)
        self._bewaar(factoren)
        return {"gebruiker": gebruiker, "apparaat": record["apparaat"], "pin": pincode}

    def vereist(self, gebruiker: str) -> bool:
        """Is er voor deze gebruiker een tweede factor ingesteld?"""
        return any(f["gebruiker"] == str(gebruiker).strip() for f in self._laad())

    def controleer(self, gebruiker: str, pin: str) -> bool:
        """Controleer de pincode; na te veel foute pogingen weigert de factor nog."""
        factoren = self._laad()
        for record in factoren:
            if record["gebruiker"] != str(gebruiker).strip():
                continue
            if record.get("pogingen", 0) >= accounts_sleutels.PIN_POGINGEN:
                raise PermissionError("De tweede factor is na te veel pogingen geblokkeerd.")
            if accounts_sleutels._verifieer(record["pin"], pin):
                record["pogingen"] = 0
                self._bewaar(factoren)
                return True
            record["pogingen"] = record.get("pogingen", 0) + 1
            self._bewaar(factoren)
            return False
        raise KeyError(f"Geen tweede factor voor {gebruiker}.")

    def uitschakelen(self, gebruiker: str) -> dict:
        """Haal de tweede factor van een gebruiker weg."""
        gebruiker = str(gebruiker).strip()
        factoren = self._laad()
        over = [f for f in factoren if f["gebruiker"] != gebruiker]
        if len(over) == len(factoren):
            raise KeyError(f"Geen tweede factor voor {gebruiker}.")
        self._bewaar(over)
        return {"uitgeschakeld": gebruiker}


# --------------------------------------------------------------------------
# 27: wachtwoordverloop
# --------------------------------------------------------------------------

def verloopcontrole(user: dict, *, nu: datetime | None = None,
                    max_dagen: int = accounts.WACHTWOORD_MAX_DAGEN) -> dict:
    """27 — Hoe oud is dit wachtwoord, en moet het vervangen worden?

    Bouwt op `accounts.wachtwoord_verlopen` voor het oordeel en rekent daarnaast uit
    hoe oud het wachtwoord is en hoeveel dagen er nog resten, zodat de melding
    concreet is. Zonder wijzigingsdatum of met een onleesbare datum verzint de
    functie niets: ze zegt dat het verloop niet te beoordelen is.
    """
    nu = _nu_bewust(nu)
    gewijzigd_op = user.get("password_changed_at")
    if not gewijzigd_op:
        return {"verlopen": False, "dagen_oud": None, "dagen_resterend": None, "grens": max_dagen,
                "tekst": "Er is geen wijzigingsdatum bekend; het verloop is niet te beoordelen."}
    try:
        gewijzigd = datetime.fromisoformat(str(gewijzigd_op))
    except ValueError:
        return {"verlopen": False, "dagen_oud": None, "dagen_resterend": None, "grens": max_dagen,
                "tekst": "De wijzigingsdatum is niet te lezen; het verloop is niet te beoordelen."}
    if gewijzigd.tzinfo is None:
        gewijzigd = gewijzigd.replace(tzinfo=nu.tzinfo)
    oud = (nu - gewijzigd).days
    verlopen = accounts.wachtwoord_verlopen(user, nu=nu, max_dagen=max_dagen)
    rest = max_dagen - oud
    return {
        "verlopen": verlopen, "dagen_oud": oud, "dagen_resterend": rest, "grens": max_dagen,
        "tekst": (f"Het wachtwoord is {oud} dagen oud en moet vervangen worden."
                  if verlopen else
                  f"Het wachtwoord is {oud} dagen oud; nog {rest} dagen tot vervanging."),
    }


def moet_wachtwoord_wijzigen(user: dict, *, nu: datetime | None = None,
                             max_dagen: int = accounts.WACHTWOORD_MAX_DAGEN) -> bool:
    """27 — De korte vraag: moet dit wachtwoord nu vervangen worden?"""
    return bool(verloopcontrole(user, nu=nu, max_dagen=max_dagen)["verlopen"])


# --------------------------------------------------------------------------
# 28: tijdgebonden toegang
# --------------------------------------------------------------------------

class Toegangsrooster:
    """28 — Toegang alleen tijdens draaidagen en binnen bepaalde uren.

    Per gebruiker staat een venster: welke weekdagen (0 = maandag) en tussen welke
    kloktijden. Het venster zelf wordt getoetst met
    `accounts_sleutels.binnen_tijdvenster`, zodat er één regel is voor wat wel en
    niet mag. Een gebruiker zonder venster komt er niet in.
    """

    #: Een redelijk standaardvenster: werkdagen tussen acht en zes.
    STANDAARD_DAGEN = (0, 1, 2, 3, 4)
    STANDAARD_VAN = "08:00"
    STANDAARD_TOT = "18:00"

    def __init__(self, pad: str | Path):
        self.pad = Path(pad)

    def _laad(self) -> dict[str, dict]:
        return dict(accounts_sleutels._lees_json(self.pad, {"vensters": {}}).get("vensters", {}))

    def _bewaar(self, vensters: dict) -> None:
        accounts_sleutels._schrijf_json(self.pad, {"vensters": vensters})

    def zet(self, gebruiker: str, *, dagen=None, van: str = STANDAARD_VAN,
            tot: str = STANDAARD_TOT) -> dict:
        """Leg het tijdvenster van een gebruiker vast; een onmogelijk venster wordt geweigerd."""
        gebruiker = str(gebruiker).strip()
        if not gebruiker:
            raise ValueError("Geef een gebruiker op.")
        gekozen = list(dagen) if dagen is not None else list(self.STANDAARD_DAGEN)
        # Meteen toetsen of het venster kloppend is; zo niet, dan komt hier de fout.
        accounts_sleutels.binnen_tijdvenster(datetime(2026, 1, 5, 12, 0),
                                             dagen=tuple(gekozen), van=van, tot=tot)
        vensters = self._laad()
        vensters[gebruiker] = {"dagen": gekozen, "van": van, "tot": tot}
        self._bewaar(vensters)
        return {"gebruiker": gebruiker, "dagen": gekozen, "van": van, "tot": tot}

    def venster(self, gebruiker: str) -> dict | None:
        """Het venster van deze gebruiker, of niets als er geen is."""
        return self._laad().get(str(gebruiker).strip())

    def toets(self, gebruiker: str, *, nu: datetime | None = None) -> dict:
        """Mag deze gebruiker nu werken, en zo niet: wanneer weer wel?"""
        venster = self.venster(gebruiker)
        if venster is None:
            return {"toegestaan": False, "gebruiker": gebruiker, "volgende": None,
                    "tekst": "Geen tijdvenster voor deze gebruiker; geen toegang."}
        uit = accounts_sleutels.binnen_tijdvenster(nu, dagen=tuple(venster["dagen"]),
                                                   van=venster["van"], tot=venster["tot"])
        uit["gebruiker"] = gebruiker
        return uit

    def mag(self, gebruiker: str, *, nu: datetime | None = None) -> bool:
        """De korte vraag: mag deze gebruiker nu binnen?"""
        return bool(self.toets(gebruiker, nu=nu).get("toegestaan"))


# --------------------------------------------------------------------------
# 29: gastaccount voor de klant
# --------------------------------------------------------------------------

#: Een gast mag uitsluitend lezen; alles wat iets verandert wordt geweigerd.
GAST_RECHTEN = frozenset({accounts.DOCUMENTS_OPEN})


def maak_gastaccount(klant: str, *, geldig_tot: str | None = None,
                     nu: datetime | None = None) -> dict:
    """29 — Een gastaccount dat alleen mag lezen.

    De gast krijgt uitsluitend het leesrecht; alles wat iets verandert wordt
    geweigerd, ook als de klant op een knop zou drukken. `geldig_tot` (JJJJ-MM-DD)
    maakt de toegang tijdelijk; zonder die datum blijft het account geldig.
    """
    klant = str(klant).strip()
    if not klant:
        raise ValueError("Geef de gast een naam (bijvoorbeeld de klant).")
    nu = _nu_bewust(nu)
    return {
        "klant": klant,
        "rol": "gast",
        "leesmodus": True,
        "capabilities": GAST_RECHTEN,
        "aangemaakt": nu.isoformat(timespec="seconds"),
        "geldig_tot": geldig_tot,
    }


def gast_mag(gast: dict, bevoegdheid: str) -> bool:
    """29 — Mag de gast dit recht? Een gast mag uitsluitend lezen."""
    return bevoegdheid in gast.get("capabilities", frozenset())


def gast_controleer(gast: dict, bevoegdheid: str) -> None:
    """29 — Weiger een handeling die de gast niet mag, in plaats van stil door te gaan."""
    if not gast_mag(gast, bevoegdheid):
        raise PermissionError(f"Een gastaccount mag niet: {BEVOEGDHEDEN.get(bevoegdheid, bevoegdheid)}.")


def gast_toegang(gast: dict, *, nu: datetime | None = None) -> dict:
    """29 — Is dit gastaccount nu nog geldig?"""
    nu = _nu_bewust(nu)
    tot = gast.get("geldig_tot")
    if not tot:
        return {"toegestaan": True, "klant": gast["klant"], "geldig_tot": None,
                "tekst": "Het gastaccount is geldig."}
    verloopt = datetime.fromisoformat(str(tot))
    if verloopt.tzinfo is None:
        verloopt = verloopt.replace(tzinfo=nu.tzinfo)
    toegestaan = nu <= verloopt
    return {"toegestaan": toegestaan, "klant": gast["klant"], "geldig_tot": tot,
            "tekst": ("Het gastaccount is geldig." if toegestaan
                      else f"Het gastaccount is verlopen sinds {tot}.")}


# --------------------------------------------------------------------------
# 30: productietoewijzing per gebruiker
# --------------------------------------------------------------------------

class Productietoewijzing:
    """30 — Welke producties horen bij welke gebruiker.

    Iemand ziet en bedient alleen de producties waaraan hij is toegewezen; een
    productie waaraan niemand is toegewezen hoort bij niemand. `zichtbaar` laat
    van een volledige lijst alleen de eigen producties over.
    """

    def __init__(self, pad: str | Path):
        self.pad = Path(pad)

    def _laad(self) -> dict[str, list[str]]:
        return dict(accounts_sleutels._lees_json(self.pad, {"toewijzingen": {}}).get("toewijzingen", {}))

    def _bewaar(self, toewijzingen: dict) -> None:
        accounts_sleutels._schrijf_json(self.pad, {"toewijzingen": toewijzingen})

    def toewijzen(self, gebruiker: str, productie: str) -> dict:
        """Wijs een gebruiker aan een productie toe."""
        gebruiker, productie = str(gebruiker).strip(), str(productie).strip()
        if not gebruiker or not productie:
            raise ValueError("Geef zowel een gebruiker als een productie op.")
        toewijzingen = self._laad()
        lijst = toewijzingen.setdefault(gebruiker, [])
        if productie not in lijst:
            lijst.append(productie)
        self._bewaar(toewijzingen)
        return {"gebruiker": gebruiker, "producties": list(lijst)}

    def intrekken(self, gebruiker: str, productie: str) -> dict:
        """Haal een toewijzing weg; een onbekende toewijzing wordt geweigerd."""
        gebruiker, productie = str(gebruiker).strip(), str(productie).strip()
        toewijzingen = self._laad()
        lijst = toewijzingen.get(gebruiker, [])
        if productie not in lijst:
            raise KeyError(f"{gebruiker} is niet toegewezen aan {productie}.")
        lijst.remove(productie)
        self._bewaar(toewijzingen)
        return {"gebruiker": gebruiker, "producties": list(lijst)}

    def producties_voor(self, gebruiker: str) -> list[str]:
        """30 — De producties waaraan deze gebruiker is toegewezen."""
        return list(self._laad().get(str(gebruiker).strip(), []))

    def toegewezen(self, gebruiker: str, productie: str) -> bool:
        """Mag deze gebruiker bij deze productie?"""
        return str(productie).strip() in self.producties_voor(gebruiker)

    def zichtbaar(self, gebruiker: str, alle_producties) -> list[str]:
        """30 — Van een volledige lijst blijven alleen de eigen producties over."""
        eigen = set(self.producties_voor(gebruiker))
        return [p for p in alle_producties if str(p).strip() in eigen]


# --------------------------------------------------------------------------
# 31: rechten per productie
# --------------------------------------------------------------------------

class Productierechten:
    """31 — Rechten per productie: upload wel voor de ene, niet voor de andere.

    De rol blijft het vertrekpunt (`accounts.can` of een eigen rol), maar per
    productie kan een recht worden toegekend of juist ingetrokken. Een uitzondering
    voor deze productie gaat vóór; zonder uitzondering geldt de rol. Zo mag dezelfde
    operator uploaden naar productie A en niet naar productie B.
    """

    def __init__(self, pad: str | Path):
        self.pad = Path(pad)

    def _laad(self) -> dict[str, dict]:
        return dict(accounts_sleutels._lees_json(self.pad, {"rechten": {}}).get("rechten", {}))

    def _bewaar(self, rechten: dict) -> None:
        accounts_sleutels._schrijf_json(self.pad, {"rechten": rechten})

    def zet(self, gebruiker: str, productie: str, bevoegdheid: str, *, toestaan: bool) -> dict:
        """31 — Geef of ontneem één recht voor één gebruiker op één productie."""
        gebruiker, productie = str(gebruiker).strip(), str(productie).strip()
        if not gebruiker or not productie:
            raise ValueError("Geef zowel een gebruiker als een productie op.")
        if bevoegdheid not in BEVOEGDHEDEN:
            raise ValueError(f"Onbekend recht: {bevoegdheid}")
        rechten = self._laad()
        afspraak = rechten.setdefault(gebruiker, {}).setdefault(
            productie, {"toegekend": [], "geweigerd": []})
        # Een recht staat in één van de twee lijsten; eerst uit beide halen.
        afspraak["toegekend"] = [b for b in afspraak["toegekend"] if b != bevoegdheid]
        afspraak["geweigerd"] = [b for b in afspraak["geweigerd"] if b != bevoegdheid]
        (afspraak["toegekend"] if toestaan else afspraak["geweigerd"]).append(bevoegdheid)
        self._bewaar(rechten)
        return {"gebruiker": gebruiker, "productie": productie,
                "toegekend": list(afspraak["toegekend"]),
                "geweigerd": list(afspraak["geweigerd"])}

    def uitzondering(self, gebruiker: str, productie: str) -> dict:
        """De rechten die voor deze gebruiker op deze productie zijn gezet."""
        afspraak = self._laad().get(str(gebruiker).strip(), {}).get(str(productie).strip())
        return dict(afspraak) if afspraak else {"toegekend": [], "geweigerd": []}

    def mag(self, gebruiker: str, productie: str, bevoegdheid: str, *,
            rol: str | None = None, basis: dict | None = None) -> bool:
        """31 — Mag deze gebruiker dit recht op deze productie?

        De volgorde: een uitzondering voor deze productie gaat vóór (geweigerd
        wint), daarna de rol (`rol` als naam uit `accounts.ROLES` of `basis` als
        eigen rol), en anders telt het recht als niet toegekend.
        """
        afspraak = self.uitzondering(gebruiker, productie)
        if bevoegdheid in afspraak["geweigerd"]:
            return False
        if bevoegdheid in afspraak["toegekend"]:
            return True
        if rol is not None:
            return accounts.can(rol, bevoegdheid)
        if basis is not None:
            return rol_mag(basis, bevoegdheid)
        return False


# --------------------------------------------------------------------------
# Overzicht
# --------------------------------------------------------------------------

def beschrijf() -> str:
    """Een leesbare tabel van deze groep voor op de opdrachtregel."""
    regels = ["Accounts en rechten (50-boek 25-31)", ""]
    regels.append(f"{'NR':<5}{'OPTIE':<34}FUNCTIE")
    for nummer, titel, functie in OPTIES:
        regels.append(f"{nummer:<5}{titel:<34}{functie}")
    regels += [
        "",
        "Beschikbare rechten: " + ", ".join(BEVOEGDHEDEN.values()),
        "Een gastaccount mag alleen: " + ", ".join(
            BEVOEGDHEDEN.get(c, c) for c in sorted(GAST_RECHTEN)),
    ]
    return "\n".join(regels)
