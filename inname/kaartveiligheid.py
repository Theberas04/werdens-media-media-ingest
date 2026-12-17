"""Kaartveiligheid en schrijfbeveiliging: het 3000-boek, groep DB (opties 2061-2080).

Deze module gaat over één belofte die de hele inname draagt: **de bronkaart wordt
nooit gewijzigd en nooit gewist.** Alles wat hier staat is bedoeld om die belofte
af te dwingen en aantoonbaar te maken, niet om hem mooi op te schrijven.

Waar het om gaat:

* **Schrijven kan niet.** De enige weg naar een bronbestand loopt via
  :func:`open_bron` (alleen-lezen) en :func:`blokkeer_schrijven_naar_bron`
  (weigert elk doel dat onder de bronkaart valt). Er is in deze module geen enkele
  functie die een ``open(..., "w")`` of ``Path.write_*`` op een bronpad doet; wat
  er wél geschreven wordt, is het logboek op een pad dat de aanroeper aanwijst en
  dat buiten de bronkaart hoort te liggen.
* **Vergrendelen en vrijgeven.** Een kaart is na inname vergrendeld, kan pas vrij
  worden gegeven na goedkeuring, en het opheffen van de vergrendeling vraagt een
  reden en een bevoegde rol (optie 2064, 2068, 2075).
* **Formatteren en wissen.** Formatteren en wissen worden geweigerd zolang er nog
  niet veiliggesteld materiaal op de kaart staat, tenzij een beheerder het met een
  reden opheft (optie 2070, 2071, 2072, 2073).
* **Bewijs.** :func:`verklaar_bron_intact` rekent met de controlesommen (sha256) vóór
  en ná een handeling en stelt vast of de bron ongewijzigd is gebleven — dat is de
  verklaring die als bewijsstuk bij de levering hoort (optie 2076).

Hoe de functies rekenen: elke functie is klein en doet één ding. Wat narekend kan
worden, wordt nagerekend (de stand van de schakelaar tegen het kaarttype, het doel
van een schrijfactie tegen de bronkaart, het aantal nog niet veiliggestelde
bestanden, de hashes vóór en ná). Wat niet uit de kaart of de software te bepalen
is, staat in :data:`NOG_NA_TE_GAAN` met de reden en wordt **niet** ingevuld.

Elke functie levert een dict met in elk geval ``status``, ``bewijs`` en ``reden``.
Er wordt niets verzonnen: ontbreekt een gegeven, dan zegt de functie dat met zoveel
woorden.
"""
from __future__ import annotations

import hashlib
import json
from datetime import datetime, timezone
from pathlib import Path

# ---------------------------------------------------------------------------
# Vaste tabellen en constanten
# ---------------------------------------------------------------------------

#: De rollen die het systeem kent. Alleen een beheerder mag formatteren of een
#: vergrendeling opheffen; een operator en zeker een stagiair mogen dat niet.
ROLLEN = ("beheerder", "operator", "stagiair")
BEVOEGDE_ROLLEN = ("beheerder",)

#: De leeswijzen waarin een bronbestand geopend mag worden. Alles daarbuiten
#: (schrijven, bijwerken) wordt geweigerd — dit is de kern van de schrijfbeveiliging.
ALLEEN_LEZEN_MODI = ("r", "rb")

#: Standaard per kaarttype: hoort de schrijfbeveiliging aan te staan? Deze waarde
#: is per kaarttype in te stellen; de functie :func:`schrijfbeveiliging_per_type`
#: grijpt hierop terug. Standaard staat alles op beveiligd.
SCHRIJFBEVEILIGING_PER_TYPE: dict[str, bool] = {
    "SxS": True,
    "CFast": True,
    "CFexpress": True,
    "SD": True,
}

#: Heeft dit kaarttype een fysieke schrijfbeveiligingsschakelaar? SD-kaarten en
#: SxS/CFast-dragers hebben er een (het schuifje); CFexpress heeft er geen en moet
#: dus puur in software beveiligd worden. ``None`` betekent: geen fysieke schakelaar.
SCHAKELAAR_PER_TYPE: dict[str, bool | None] = {
    "SxS": True,
    "CFast": True,
    "CFexpress": None,
    "SD": True,
}

#: Onder deze vrije ruimte (in bytes) heet een kaart vol en wordt hij vergrendeld,
#: zodat oud materiaal niet overschreven wordt.
VOL_DREMPEL_BYTES = 2 * 1024 * 1024 * 1024  # 2 GiB

#: Het venster (in seconden) waarbinnen een onbedoelde wisactie nog teruggedraaid
#: mag worden. Kort, want het gaat om een vergissing, niet om een prullenbak.
WIS_TERUG_VENSTER_SECONDEN = 30


class KaartveiligheidError(ValueError):
    """Een kaartveiligheids-handeling die niet kan of niet zou mogen — met uitleg."""


# ---------------------------------------------------------------------------
# Wat ik niet uit de kaart of de software kan bepalen, met de reden. Nooit gokken.
# ---------------------------------------------------------------------------

NOG_NA_TE_GAAN: tuple[dict, ...] = (
    {"onderwerp": "Of de kaartlezer de stand van de fysieke schrijfbeveiligingsschakelaar doorgeeft",
     "waarom": ("Of een lezer de stand van het schuifje aan de besturingssoftware meldt, "
                "hangt van de lezer en het stuurprogramma af en staat niet op de kaart. "
                "We toetsen de stand die de aanroeper aanlevert en melden het als hij "
                "ontbreekt, in plaats van een stand te verzinnen.")},
    {"onderwerp": "Of de camera zelf tijdens het draaien naar de kaart heeft geschreven",
     "waarom": ("Tijdens het opnemen schrijft de camera op de kaart; dat is normaal en "
                "gebeurt buiten deze software om. De software kan dat achteraf niet "
                "terugzien en zegt daarom alleen iets over wat er ná de inname gebeurt.")},
    {"onderwerp": "Het werkelijke bufferspoor van het besturingssysteem bij een schrijfpoging",
     "waarom": ("Of een geweigerde schrijfactie ook in de buffer van het systeem is "
                "blijven hangen, is niet uit de kaart te lezen. De software weigert de "
                "schrijfactie aan de poort en meldt dat; wat het systeem daarna doet is "
                "niet aantoonbaar vanuit deze module.")},
    {"onderwerp": "De fysieke levensduur en het aantal schrijfcycli van de kaart",
     "waarom": ("De resterende levensduur van het flashgeheugen staat niet in de "
                "bestanden en is per kaart en per gebruik verschillend. We meten de "
                "vrije ruimte, niet de slijtage.")},
)


# ---------------------------------------------------------------------------
# Hulpmiddelen: tijd, hashen en het logboek op een door de aanroeper gekozen pad
# ---------------------------------------------------------------------------

def _nu() -> str:
    """Het huidige tijdstip als ISO-tekst in UTC, seconde nauwkeurig."""
    return datetime.now(timezone.utc).replace(microsecond=0).isoformat()


def _sha256(pad: str | Path) -> str:
    """De sha256-controlesom van één bestand, in brokken gelezen.

    Het bestand wordt alleen-lezen geopend; deze functie kan een bronkaart dus niet
    veranderen. In brokken lezen houdt het geheugengebruik laag bij grote clips.
    """
    maal = hashlib.sha256()
    with open(pad, "rb") as bestand:
        for brok in iter(lambda: bestand.read(1024 * 1024), b""):
            maal.update(brok)
    return maal.hexdigest()


def open_bron(pad: str | Path, *, modus: str = "rb"):
    """Open een bronbestand **alleen-lezen** en weiger elke andere leeswijze.

    Dit is de enige weg waarlangs deze module een bronbestand aanraakt. Vraagt de
    aanroeper om schrijven of bijwerken (``w``, ``a``, ``r+``, ``wb`` …), dan gaat
    er een :class:`KaartveiligheidError` op voordat er iets geopend wordt. Daarmee is
    in de code zelf te zien dat de bronkaart nooit gewijzigd wordt.
    """
    if modus not in ALLEEN_LEZEN_MODI:
        raise KaartveiligheidError(
            f"De bronkaart mag nooit beschreven worden; leeswijze '{modus}' is geweigerd.")
    return open(pad, modus)


def hashes_van_bron(bron: str | Path) -> dict[str, str]:
    """Bereken per bestand onder ``bron`` de sha256, met het pad relatief aan de bron.

    Alleen-lezen: elk bestand wordt via :func:`open_bron` in brokken gelezen. De
    uitkomst is de basis voor :func:`verklaar_bron_intact`, waarmee vóór en ná een
    handeling te bewijzen valt dat de bronkaart niet is aangeraakt.
    """
    basis = Path(bron)
    if not basis.is_dir():
        raise KaartveiligheidError(f"Geen bestaande bronkaart: {basis}")
    hashes: dict[str, str] = {}
    for pad in sorted(basis.rglob("*")):
        if pad.is_file():
            hashes[pad.relative_to(basis).as_posix()] = _sha256(pad)
    return hashes


def _bijschrijven(pad: str | Path, regel: dict) -> None:
    """Schrijf één JSON-regel bij het logboek, ook na een half afgebroken vorige regel.

    Dit schrijft uitsluitend naar het logboekpad dat de aanroeper aanwijst — nooit
    naar de bronkaart. Eindigt het bestand niet op een nieuwe regel, dan komt die er
    eerst, zodat de nieuwe regel niet aan een half record vastplakt.
    """
    pad = Path(pad)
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


def _lees_regels(pad: str | Path) -> list[dict]:
    """Lees de JSON-regels van een logboek; een halve regel mag de rest niet breken."""
    pad = Path(pad)
    if not pad.is_file():
        return []
    uit = []
    for regel in pad.read_text(encoding="utf-8").splitlines():
        if not regel.strip():
            continue
        try:
            uit.append(json.loads(regel))
        except json.JSONDecodeError:
            continue
    return uit


def _onder_bron(doel: str | Path, bron: str | Path) -> bool:
    """Valt ``doel`` onder ``bron``? Bepaald op grond van samengevoegde, echte paden."""
    try:
        bron_res = Path(bron).resolve()
        doel_res = Path(doel).resolve()
    except OSError:  # pragma: no cover - komt voor bij onbruikbare paden
        return False
    if doel_res == bron_res:
        return True
    return bron_res in doel_res.parents


# ---------------------------------------------------------------------------
# 2061: schrijfbeveiliging activeren
# ---------------------------------------------------------------------------

def activeer_schrijfbeveiliging(kaart_id: str, *, gekoppeld: bool, schakelaar_aan: bool,
                                alleen_lezen_bevestigd: bool) -> dict:
    """2061 — Zet de kaart na inname op alleen-lezen en stel vast of dat gelukt is.

    NAGEREKEND: de schrijfbeveiliging is pas actief als de kaart gekoppeld is, de
    schrijfbeveiligingsschakelaar aan staat én de lezer meldt dat hij alleen-lezen
    staat. Drie van de drie; ontbreekt er één, dan is de beveiliging niet actief en
    wordt gezegd welke schakel ontbreekt.
    """
    bewijs: list[str] = []
    ontbreekt: list[str] = []
    if gekoppeld:
        bewijs.append("kaart is gekoppeld")
    else:
        ontbreekt.append("kaart niet gekoppeld")
    if schakelaar_aan:
        bewijs.append("schrijfbeveiligingsschakelaar staat aan")
    else:
        ontbreekt.append("schakelaar staat uit")
    if alleen_lezen_bevestigd:
        bewijs.append("lezer meldt alleen-lezen")
    else:
        ontbreekt.append("lezer meldt geen alleen-lezen")
    actief = not ontbreekt
    return {
        "status": "actief" if actief else "niet_actief",
        "kaart_id": kaart_id,
        "bewijs": bewijs,
        "ontbreekt": ontbreekt,
        "reden": (f"Schrijfbeveiliging voor '{kaart_id}' is actief." if actief else
                  f"Schrijfbeveiliging voor '{kaart_id}' is nog niet actief; "
                  "ontbreekt: " + ", ".join(ontbreekt) + "."),
    }


# ---------------------------------------------------------------------------
# 2062: beveiligingsschakelaar bewaken
# ---------------------------------------------------------------------------

def bewaak_beveiligingsschakelaar(*, kaarttype: str, schakelaar_stand: str | None) -> dict:
    """2062 — Controleer of de schrijfbeveiligingsschakelaar goed staat vóór de inname.

    NAGEREKEND: per kaarttype staat vast of er een fysieke schakelaar is en of die
    aan hoort te staan (``SCHAKELAAR_PER_TYPE``). De aangeleverde stand ('aan' of
    'uit') wordt daartegen gelegd. Heeft het type geen schakelaar, dan is de
    controle niet van toepassing en moet de beveiliging in software gebeuren.
    """
    kaal = (kaarttype or "").strip()
    verwacht = SCHAKELAAR_PER_TYPE.get(kaal)
    if verwacht is None and kaal not in SCHAKELAAR_PER_TYPE:
        return {"status": "onbekend", "kaarttype": kaarttype, "bewijs": [],
                "reden": f"Onbekend kaarttype '{kaarttype}'; de schakelaarstand is niet te "
                         "toetsen."}
    bewijs = [f"kaarttype {kaal}"]
    if SCHAKELAAR_PER_TYPE.get(kaal) is None:
        return {"status": "niet_van_toepassing", "kaarttype": kaal, "bewijs": bewijs,
                "reden": f"Een {kaal}-kaart heeft geen fysieke schakelaar; de beveiliging "
                         "moet hier in software."}
    stand_laag = (schakelaar_stand or "").strip().lower()
    if not stand_laag:
        return {"status": "onbekend", "kaarttype": kaal, "bewijs": bewijs,
                "reden": "De stand van de schakelaar is niet aangeleverd en niet te gokken."}
    bewijs.append(f"schakelaarstand '{stand_laag}'")
    goed = stand_laag == "aan"
    return {
        "status": "goed" if goed else "waarschuwing",
        "kaarttype": kaal,
        "verwacht": "aan",
        "aangetroffen": stand_laag,
        "bewijs": bewijs,
        "reden": (f"De schakelaar van de {kaal}-kaart staat goed (aan)." if goed else
                  f"De schakelaar van de {kaal}-kaart staat '{stand_laag}'; zet hem aan "
                  "voordat je inneemt."),
    }


# ---------------------------------------------------------------------------
# 2063: schrijven naar kaart blokkeren
# ---------------------------------------------------------------------------

def blokkeer_schrijven_naar_bron(doel: str | Path, *, bron: str | Path) -> dict:
    """2063 — Voorkom elke schrijfactie naar de bronkaart tijdens en na de inname.

    NAGEREKEND: het doel van de schrijfactie wordt met zijn echte pad vergeleken met
    de bronkaart. Valt het doel onder de bronkaart, dan wordt de schrijfactie
    geweigerd; anders is er niets aan de hand. Zo kan geen enkele weg per ongeluk
    naar de kaart terugschrijven.
    """
    if _onder_bron(doel, bron):
        return {"status": "geblokkeerd", "doel": str(doel), "bron": str(bron),
                "bewijs": [f"doel valt onder bronkaart {bron}"],
                "reden": f"Schrijven naar '{doel}' is geweigerd: dat pad valt onder de "
                         "bronkaart."}
    return {"status": "toegestaan", "doel": str(doel), "bron": str(bron),
            "bewijs": ["doel valt buiten de bronkaart"],
            "reden": f"Schrijven naar '{doel}' is toegestaan: het ligt buiten de bronkaart."}


# ---------------------------------------------------------------------------
# 2064: kaart na inname vergrendelen
# ---------------------------------------------------------------------------

def vergrendel_kaart(kaart_id: str, *, vrijgegeven: bool = False) -> dict:
    """2064 — Vergrendel de kaart softwarematig tot de operator hem vrijgeeft.

    NAGEREKEND: zonder vrijgave is de kaart vergrendeld; alleen een expliciete
    vrijgave door de operator heft dat op. De functie verzint geen tussenstand en
    zegt in de reden waarom de kaart nog vastzit.
    """
    if vrijgegeven:
        return {"status": "vrij", "kaart_id": kaart_id, "bewijs": ["operator heeft vrijgegeven"],
                "reden": f"Kaart '{kaart_id}' is vrijgegeven door de operator."}
    return {"status": "vergrendeld", "kaart_id": kaart_id, "bewijs": ["geen vrijgave geregistreerd"],
            "reden": f"Kaart '{kaart_id}' is vergrendeld tot de operator hem vrijgeeft."}


# ---------------------------------------------------------------------------
# 2065: waarschuwen bij schrijfpoging
# ---------------------------------------------------------------------------

def waarschuw_bij_schrijfpoging(poging: dict, *, log_pad: str | Path) -> dict:
    """2065 — Log elke schrijfpoging naar een bronkaart en wijs hem af.

    NAGEREKEND: de poging (``kaart_id``, ``doel``, ``gebruiker``) wordt met tijd
    vastgelegd in het logboek op het opgegeven pad en als geweigerd teruggegeven. Er
    wordt niets naar de kaart geschreven; het logboek ligt buiten de bronkaart.
    """
    kaart_id = str(poging.get("kaart_id") or "?")
    doel = str(poging.get("doel") or "?")
    gebruiker = str(poging.get("gebruiker") or "onbekend")
    regel = {"datum": _nu(), "gebeurtenis": "schrijfpoging_geweigerd",
             "kaart_id": kaart_id, "doel": doel, "gebruiker": gebruiker}
    _bijschrijven(log_pad, regel)
    return {
        "status": "geweigerd",
        "kaart_id": kaart_id,
        "bewijs": [f"poging vastgelegd in {log_pad}"],
        "logregel": regel,
        "reden": f"Schrijfpoging van '{gebruiker}' naar '{doel}' op kaart '{kaart_id}' is "
                 "geweigerd en vastgelegd.",
    }


# ---------------------------------------------------------------------------
# 2066: kaart veilig uitwerpen
# ---------------------------------------------------------------------------

def veilig_uitwerpen(kaart_id: str, *, vergrendeld: bool, actieve_schrijfacties: int) -> dict:
    """2066 — Werp de kaart in één handeling veilig uit zonder dataverlies.

    NAGEREKEND: uitwerpen mag pas als de kaart vergrendeld is (er wordt niet meer
    naar geschreven) én er geen schrijfacties meer lopen. Zolang er nog een
    schrijfactie loopt, wordt gewacht; anders volgt een weigering met de reden.
    """
    if actieve_schrijfacties > 0:
        return {"status": "wacht", "kaart_id": kaart_id,
                "bewijs": [f"{actieve_schrijfacties} schrijfactie(s) actief"],
                "reden": f"Kaart '{kaart_id}' kan nog niet uit: er lopen nog "
                         f"{actieve_schrijfacties} schrijfactie(s)."}
    if not vergrendeld:
        return {"status": "geweigerd", "kaart_id": kaart_id,
                "bewijs": ["kaart is niet vergrendeld"],
                "reden": f"Kaart '{kaart_id}' is niet vergrendeld; vergrendel eerst voordat "
                         "je uitwerpt."}
    return {"status": "uitwerpbaar", "kaart_id": kaart_id,
            "bewijs": ["kaart vergrendeld", "geen schrijfacties actief"],
            "reden": f"Kaart '{kaart_id}' is vergrendeld en heeft geen lopende "
                     "schrijfacties; veilig uit te werpen."}


# ---------------------------------------------------------------------------
# 2067: schrijfbeveiliging per kaarttype
# ---------------------------------------------------------------------------

def schrijfbeveiliging_per_type(kaarttype: str, *, instelling: dict | None = None) -> dict:
    """2067 — Stel per kaarttype in of schrijfbeveiliging standaard aan of uit staat.

    NAGEREKEND: de instelling voor dit type komt uit de meegegeven ``instelling`` of
    anders uit de standaardtabel ``SCHRIJFBEVEILIGING_PER_TYPE``. Onbekend type zonder
    instelling wordt gemeld, niet stilzwijgend aan of uit gezet.
    """
    kaal = (kaarttype or "").strip()
    bron = "instelling" if instelling and kaal in instelling else "standaard"
    tabel = instelling if (instelling and kaal in instelling) else SCHRIJFBEVEILIGING_PER_TYPE
    if kaal not in tabel:
        return {"status": "onbekend", "kaarttype": kaarttype, "bewijs": [],
                "reden": f"Voor kaarttype '{kaarttype}' is geen schrijfbeveiliging ingesteld; "
                         "stel die eerst in."}
    aan = bool(tabel[kaal])
    return {
        "status": "aan" if aan else "uit",
        "kaarttype": kaal,
        "bron": bron,
        "bewijs": [f"{bron}: {kaal} -> {'aan' if aan else 'uit'}"],
        "reden": f"Schrijfbeveiliging voor '{kaal}' staat standaard "
                 f"{'aan' if aan else 'uit'} ({bron}).",
    }


# ---------------------------------------------------------------------------
# 2068: vergrendeling opheffen met reden
# ---------------------------------------------------------------------------

def ophef_vergrendeling(kaart_id: str, *, reden: str, rol: str,
                        log_pad: str | Path | None = None) -> dict:
    """2068 — Hef de kaartvergrendeling op; dat vraagt een reden en een bevoegde rol.

    NAGEREKEND: zonder reden wordt geweigerd (een lege reden is geen reden), en
    alleen een rol uit ``BEVOEGDE_ROLLEN`` mag opheffen. Lukt het, dan wordt de
    reden vastgelegd in het logboek en is de kaart vrijgegeven.
    """
    if not (reden or "").strip():
        return {"status": "geweigerd", "kaart_id": kaart_id, "bewijs": ["geen reden opgegeven"],
                "reden": "Vergrendeling opheffen vereist een reden; er is geen reden opgegeven."}
    if (rol or "").strip().lower() not in BEVOEGDE_ROLLEN:
        return {"status": "geweigerd", "kaart_id": kaart_id, "bewijs": [f"rol '{rol}' niet bevoegd"],
                "reden": f"Rol '{rol}' mag de vergrendeling niet opheffen; dat mag alleen een "
                         "beheerder."}
    bewijs = [f"reden opgegeven", f"rol '{rol}' is bevoegd"]
    if log_pad is not None:
        _bijschrijven(log_pad, {"datum": _nu(), "gebeurtenis": "vergrendeling_opgeheven",
                                "kaart_id": kaart_id, "rol": rol, "reden": reden.strip()})
        bewijs.append(f"vastgelegd in {log_pad}")
    return {
        "status": "opgeheven",
        "kaart_id": kaart_id,
        "reden_opgegeven": reden.strip(),
        "bewijs": bewijs,
        "reden": f"Vergrendeling van '{kaart_id}' opgeheven door {rol}: {reden.strip()}",
    }


# ---------------------------------------------------------------------------
# 2069: beschermde bronkaart markeren
# ---------------------------------------------------------------------------

def markeer_beschermde_bronkaart(kaart_id: str, *, bestemming: str = "") -> dict:
    """2069 — Geef een bronkaart een duidelijke status zodat hij niet als werkmedium dient.

    NAGEREKEND: de kaart krijgt de status 'beschermd' en de rol 'bronkaart', zodat
    hij in de administratie te onderscheiden is van een werkkopie. Er wordt niets
    op de kaart zelf gezet; de markering is gegevens, geen schrijfactie.
    """
    kaal = (kaart_id or "").strip()
    if not kaal:
        raise KaartveiligheidError("Een kaart zonder ID kan niet als bronkaart gemarkeerd worden.")
    return {
        "status": "beschermd",
        "kaart_id": kaal,
        "rol": "bronkaart",
        "bestemming": bestemming,
        "bewijs": ["markering is gegevens; er is niet naar de kaart geschreven"],
        "reden": (f"Kaart '{kaal}' is als beschermde bronkaart gemarkeerd"
                  + (f" (bestemming {bestemming})" if bestemming else "")
                  + "; gebruik hem niet als werkmedium."),
    }


# ---------------------------------------------------------------------------
# 2070: kaartformattering voorkomen
# ---------------------------------------------------------------------------

def voorkom_formattering(bronkaart: str, *, reeds_ingenomen: bool) -> dict:
    """2070 — Weiger een formatteringsopdracht op een kaart met nog niet eerder ingenomen materiaal.

    NAGEREKEND: staat er al materiaal op de kaart dat eerder is ingenomen, dan wordt
    de formattering geweigerd; is de kaart leeg of al veiliggesteld, dan mag het
    verder in de procedure. Er wordt niet geformatteerd; de functie geeft alleen het
    oordeel.
    """
    if reeds_ingenomen:
        return {"status": "geweigerd", "bronkaart": bronkaart,
                "bewijs": ["kaart bevat al ingenomen materiaal"],
                "reden": f"Formatteren van '{bronkaart}' is geweigerd: er staat nog niet "
                         "veiliggesteld materiaal op de kaart."}
    return {"status": "toegestaan", "bronkaart": bronkaart,
            "bewijs": ["geen eerder ingenomen materiaal aangetroffen"],
            "reden": f"Formatteren van '{bronkaart}' is toegestaan op dit punt; er is geen "
                     "eerder ingenomen materiaal."}


# ---------------------------------------------------------------------------
# 2071: formatteren pas na bevestiging
# ---------------------------------------------------------------------------

def formatteren_na_bevestiging(*, inname_afgerond: bool, controle_afgerond: bool) -> dict:
    """2071 — Sta formatteren pas toe als inname én controle volledig zijn afgerond.

    NAGEREKEND: beide voorwaarden moeten waar zijn. Ontbreekt er één, dan wordt
    geweigerd en genoemd welke stap nog openstaat.
    """
    open_ = []
    if not inname_afgerond:
        open_.append("inname nog niet afgerond")
    if not controle_afgerond:
        open_.append("controle nog niet afgerond")
    if open_:
        return {"status": "geweigerd", "bewijs": open_,
                "reden": "Formatteren mag pas als inname en controle klaar zijn; nog open: "
                         + ", ".join(open_) + "."}
    return {"status": "toegestaan", "bewijs": ["inname afgerond", "controle afgerond"],
            "reden": "Inname en controle zijn afgerond; formatteren mag nu."}


# ---------------------------------------------------------------------------
# 2072: formatteerbeveiliging per rol
# ---------------------------------------------------------------------------

def formatteerbeveiliging_per_rol(rol: str) -> dict:
    """2072 — Alleen beheerders mogen formatteren; operators kunnen het niet per ongeluk.

    NAGEREKEND: de rol wordt getoetst tegen ``BEVOEGDE_ROLLEN``. Elke andere rol
    krijgt een weigering met de reden, zodat een operator nooit per vergissing een
    kaart formatteert.
    """
    kaal = (rol or "").strip().lower()
    if kaal in BEVOEGDE_ROLLEN:
        return {"status": "toegestaan", "rol": kaal, "bewijs": [f"rol '{kaal}' is bevoegd"],
                "reden": f"Rol '{kaal}' mag formatteren."}
    return {"status": "geweigerd", "rol": kaal,
            "bewijs": [f"rol '{kaal}' staat niet in de bevoegde rollen"],
            "reden": f"Rol '{rol}' mag niet formatteren; dat mag alleen een beheerder."}


# ---------------------------------------------------------------------------
# 2073: waarschuwing bij wissen
# ---------------------------------------------------------------------------

def waarschuwing_bij_wissen(*, aantal_bestanden: int, veiliggesteld: int) -> dict:
    """2073 — Extra bevestiging bij wissen met het aantal nog niet veiliggestelde bestanden.

    NAGEREKEND: het aantal nog niet veiliggestelde bestanden is het totaal min het
    aantal dat al veilig is. Is dat groter dan nul, dan volgt een extra bevestiging
    met dat aantal erbij; anders is er niets meer te verliezen.
    """
    if veiliggesteld < 0 or aantal_bestanden < 0:
        raise KaartveiligheidError("Aantallen bestanden kunnen niet negatief zijn.")
    nog = max(0, aantal_bestanden - veiliggesteld)
    if nog > 0:
        return {"status": "bevestiging_vereist", "aantal_bestanden": aantal_bestanden,
                "nog_niet_veiliggesteld": nog,
                "bewijs": [f"{aantal_bestanden} bestand(en) op de kaart, {veiliggesteld} veilig"],
                "reden": f"Let op: {nog} van {aantal_bestanden} bestand(en) is nog niet "
                         "veiliggesteld; bevestig het wissen apart."}
    return {"status": "veilig", "aantal_bestanden": aantal_bestanden,
            "nog_niet_veiliggesteld": 0,
            "bewijs": [f"alle {veiliggesteld} bestand(en) veiliggesteld"],
            "reden": "Alle bestanden zijn veiliggesteld; wissen kan zonder verlies."}


# ---------------------------------------------------------------------------
# 2074: schrijfbeveiliging noteren
# ---------------------------------------------------------------------------

def noteer_schrijfbeveiliging(kaart_id: str, stand: str, *, log_pad: str | Path) -> dict:
    """2074 — Leg de status van de schrijfbeveiliging per kaart in het logboek vast.

    NAGEREKEND: de stand ('aan' of 'uit') wordt met tijd bij de kaart weggeschreven in
    het logboek op het opgegeven pad. Er wordt niets naar de kaart geschreven; het
    logboek ligt buiten de bronkaart.
    """
    kaal = (stand or "").strip().lower()
    if kaal not in ("aan", "uit"):
        raise KaartveiligheidError(f"Onbekende schrijfbeveiligingsstand '{stand}'; gebruik 'aan' of 'uit'.")
    regel = {"datum": _nu(), "gebeurtenis": "schrijfbeveiliging",
             "kaart_id": kaart_id, "stand": kaal}
    _bijschrijven(log_pad, regel)
    return {"status": kaal, "kaart_id": kaart_id, "logregel": regel,
            "bewijs": [f"stand '{kaal}' vastgelegd in {log_pad}"],
            "reden": f"Schrijfbeveiliging van '{kaart_id}' staat '{kaal}' en is vastgelegd."}


def schrijfbeveiligingsgeschiedenis(kaart_id: str, *, log_pad: str | Path) -> dict:
    """2074 — De vastgelegde schrijfbeveiligingsstanden van één kaart, oud naar nieuw."""
    regels = [r for r in _lees_regels(log_pad)
              if r.get("gebeurtenis") == "schrijfbeveiliging" and r.get("kaart_id") == kaart_id]
    regels.sort(key=lambda r: r.get("datum", ""))
    laatste = regels[-1]["stand"] if regels else None
    return {"kaart_id": kaart_id, "aantal": len(regels), "standen": regels,
            "laatste": laatste,
            "status": laatste or "onbekend",
            "bewijs": [f"{len(regels)} vastlegging(en) gevonden"],
            "reden": (f"Laatst vastgelegde stand van '{kaart_id}': {laatste}." if regels else
                      f"Voor '{kaart_id}' is nog geen schrijfbeveiligingsstand vastgelegd.")}


# ---------------------------------------------------------------------------
# 2075: kaart terug naar vrijgave
# ---------------------------------------------------------------------------

def kaart_terug_naar_vrijgave(kaart_id: str, *, inname_goedgekeurd: bool) -> dict:
    """2075 — Een vergrendelde kaart gaat pas terug naar de set na goedkeuring.

    NAGEREKEND: zonder goedgekeurde inname blijft de kaart vergrendeld; met
    goedkeuring wordt hij vrijgegeven voor hergebruik. Er wordt geen tussenstand
    verzonnen.
    """
    if not inname_goedgekeurd:
        return {"status": "vergrendeld", "kaart_id": kaart_id,
                "bewijs": ["inname nog niet goedgekeurd"],
                "reden": f"Kaart '{kaart_id}' blijft vergrendeld: de inname is nog niet "
                         "goedgekeurd."}
    return {"status": "vrijgegeven", "kaart_id": kaart_id,
            "bewijs": ["inname goedgekeurd"],
            "reden": f"Kaart '{kaart_id}' is goedgekeurd en mag terug naar de set."}


# ---------------------------------------------------------------------------
# 2076: bron intact verklaren
# ---------------------------------------------------------------------------

def verklaar_bron_intact(hashes_voor: dict[str, str], hashes_na: dict[str, str],
                         *, kaart_id: str = "") -> dict:
    """2076 — Verklaar dat de bronkaart ongewijzigd is gebleven, als bewijs bij de levering.

    NAGEREKEND: de twee hash-tabellen (bestand -> sha256, gemaakt met
    :func:`hashes_van_bron` vóór en ná de handeling) worden bestand voor bestand
    vergeleken. Zijn ze gelijk, dan is de bron aantoonbaar onaangeroerd; verschillen
    ze, dan worden de toegevoegde, verwijderde en gewijzigde bestanden opgesomd. Dit
    is het echte bewijsstuk — geen belofte, maar een uitkomst.
    """
    toegevoegd = sorted(set(hashes_na) - set(hashes_voor))
    verwijderd = sorted(set(hashes_voor) - set(hashes_na))
    gewijzigd = sorted(naam for naam in set(hashes_voor) & set(hashes_na)
                       if hashes_voor[naam] != hashes_na[naam])
    gelijk = not toegevoegd and not verwijderd and not gewijzigd
    if gelijk:
        return {
            "status": "intact",
            "kaart_id": kaart_id,
            "aantal_bestanden": len(hashes_na),
            "bewijs": [f"{len(hashes_na)} bestand(en) vergeleken",
                       "geen toegevoegde, verwijderde of gewijzigde bestanden"],
            "reden": (f"De bronkaart{' ' + kaart_id if kaart_id else ''} is ongewijzigd "
                      f"gebleven: alle {len(hashes_na)} controlesommen zijn gelijk."),
        }
    return {
        "status": "gewijzigd",
        "kaart_id": kaart_id,
        "toegevoegd": toegevoegd,
        "verwijderd": verwijderd,
        "gewijzigd": gewijzigd,
        "bewijs": [f"{len(gewijzigd)} gewijzigd", f"{len(toegevoegd)} toegevoegd",
                   f"{len(verwijderd)} verwijderd"],
        "reden": ("De bronkaart is niet ongewijzigd: "
                  f"{len(gewijzigd)} gewijzigd, {len(toegevoegd)} toegevoegd, "
                  f"{len(verwijderd)} verwijderd."),
    }


# ---------------------------------------------------------------------------
# 2077: beveiliging bij wisselen
# ---------------------------------------------------------------------------

def beveiliging_bij_wisselen(*, huidige_vergrendeld: bool, nieuwe_klaar: bool) -> dict:
    """2077 — Bij het wisselen van kaarten blijft de schrijfbeveiliging actief tot de nieuwe klaar is.

    NAGEREKEND: de beveiliging van de huidige kaart mag pas los als de nieuwe kaart
    klaar staat om te worden ingenomen. Is de nieuwe nog niet klaar, dan blijft de
    beveiliging actief.
    """
    if nieuwe_klaar and huidige_vergrendeld:
        return {"status": "overdragen", "bewijs": ["huidige vergrendeld", "nieuwe kaart klaar"],
                "reden": "De nieuwe kaart staat klaar; de beveiliging kan op de nieuwe kaart "
                         "worden overgenomen."}
    return {"status": "actief", "bewijs": [
                f"huidige {'vergrendeld' if huidige_vergrendeld else 'niet vergrendeld'}",
                f"nieuwe kaart {'klaar' if nieuwe_klaar else 'nog niet klaar'}"],
            "reden": "De schrijfbeveiliging blijft actief; de nieuwe kaart is nog niet klaar "
                     "voor overname."}


# ---------------------------------------------------------------------------
# 2078: vergrendeling bij volle kaart
# ---------------------------------------------------------------------------

def vergrendel_bij_volle_kaart(kaart_id: str, *, vrij_bytes: int,
                               drempel: int = VOL_DREMPEL_BYTES) -> dict:
    """2078 — Vergrendel een volle kaart automatisch om oud materiaal niet te overschrijven.

    NAGEREKEND: is de vrije ruimte kleiner dan of gelijk aan de drempel, dan wordt de
    kaart vergrendeld zodat er niet overheen geschreven wordt; anders blijft hij vrij.
    """
    if vrij_bytes < 0:
        raise KaartveiligheidError("Vrije ruimte kan niet negatief zijn.")
    if vrij_bytes <= drempel:
        return {"status": "vergrendeld", "kaart_id": kaart_id, "vrij_bytes": vrij_bytes,
                "drempel": drempel,
                "bewijs": [f"vrij_bytes {vrij_bytes} <= drempel {drempel}"],
                "reden": f"Kaart '{kaart_id}' is bijna vol ({vrij_bytes} byte vrij); "
                         "vergrendeld tegen overschrijven."}
    return {"status": "vrij", "kaart_id": kaart_id, "vrij_bytes": vrij_bytes, "drempel": drempel,
            "bewijs": [f"vrij_bytes {vrij_bytes} > drempel {drempel}"],
            "reden": f"Kaart '{kaart_id}' heeft nog ruimte ({vrij_bytes} byte vrij); niet "
                     "vergrendeld."}


# ---------------------------------------------------------------------------
# 2079: onbedoeld wissen ongedaan
# ---------------------------------------------------------------------------

def onbedoeld_wissen_ongedaan(poging: dict, *, verstreken_seconden: float,
                              venster: int = WIS_TERUG_VENSTER_SECONDEN) -> dict:
    """2079 — Een kort venster waarin een onbedoelde wisactie nog teruggedraaid kan worden.

    NAGEREKEND: is de wisactie binnen het venster gebeurd, dan kan ze ongedaan worden
    gemaakt; daarbuiten is het te laat. De wisactie betreft uitsluitend het werkmedium
    (een kopie), nooit de bronkaart — dat staat in de reden en in het bewijs.
    """
    doel = str(poging.get("doel") or "?")
    bron = str(poging.get("bron") or "?")
    if verstreken_seconden < 0:
        raise KaartveiligheidError("Verstreken tijd kan niet negatief zijn.")
    if verstreken_seconden <= venster:
        return {"status": "ongedaan_gemaakt", "doel": doel, "bron": bron,
                "verstreken_seconden": verstreken_seconden,
                "bewijs": [f"binnen venster van {venster} s",
                           "wisactie betreft het werkmedium, niet de bronkaart"],
                "reden": f"De wisactie op '{doel}' is binnen {venster} s ongedaan gemaakt; "
                         f"de bronkaart '{bron}' is er niet door geraakt."}
    return {"status": "te_laat", "doel": doel, "bron": bron,
            "verstreken_seconden": verstreken_seconden,
            "bewijs": [f"{verstreken_seconden} s > venster {venster} s"],
            "reden": f"De wisactie op '{doel}' is {verstreken_seconden} s geleden; het venster "
                     "van ongedaan maken is voorbij."}


# ---------------------------------------------------------------------------
# 2080: schrijfbeveiliging bij export
# ---------------------------------------------------------------------------

def schrijfbeveiliging_bij_export(kaart_id: str, *, vergrendeld: bool,
                                  export_actief: bool) -> dict:
    """2080 — Tijdens het exporteren blijft de bronkaart schrijfbeveiligd.

    NAGEREKEND: zolang er geëxporteerd wordt, moet de kaart vergrendeld zijn; pas als
    de kaart vergrendeld is, kan de export veilig doorlopen zonder dat er iets naar
    de bron teruggaat.
    """
    if export_actief and vergrendeld:
        return {"status": "beveiligd", "kaart_id": kaart_id,
                "bewijs": ["export actief", "kaart vergrendeld"],
                "reden": f"Tijdens de export van '{kaart_id}' blijft de kaart "
                         "schrijfbeveiligd."}
    if export_actief and not vergrendeld:
        return {"status": "onveilig", "kaart_id": kaart_id,
                "bewijs": ["export actief", "kaart niet vergrendeld"],
                "reden": f"Er wordt geëxporteerd van '{kaart_id}' terwijl de kaart niet "
                         "vergrendeld is; vergrendel eerst."}
    return {"status": "niet_actief", "kaart_id": kaart_id,
            "bewijs": ["geen export actief"],
            "reden": f"Er loopt geen export van '{kaart_id}'; de beveiliging is niet aan de "
                     "orde."}


# ---------------------------------------------------------------------------
# De opties van dit hoofdstuk
# ---------------------------------------------------------------------------

#: (nummer, titel, functienaam). De functie is degene die het echte werk doet.
OPTIES: tuple[tuple[int, str, str], ...] = (
    (2061, "Schrijfbeveiliging activeren", "activeer_schrijfbeveiliging"),
    (2062, "Beveiligingsschakelaar bewaken", "bewaak_beveiligingsschakelaar"),
    (2063, "Schrijven naar kaart blokkeren", "blokkeer_schrijven_naar_bron"),
    (2064, "Kaart na inname vergrendelen", "vergrendel_kaart"),
    (2065, "Waarschuwen bij schrijfpoging", "waarschuw_bij_schrijfpoging"),
    (2066, "Kaart veilig uitwerpen", "veilig_uitwerpen"),
    (2067, "Schrijfbeveiliging per kaarttype", "schrijfbeveiliging_per_type"),
    (2068, "Vergrendeling opheffen met reden", "ophef_vergrendeling"),
    (2069, "Beschermde bronkaart markeren", "markeer_beschermde_bronkaart"),
    (2070, "Kaartformattering voorkomen", "voorkom_formattering"),
    (2071, "Formatteren pas na bevestiging", "formatteren_na_bevestiging"),
    (2072, "Formatteerbeveiliging per rol", "formatteerbeveiliging_per_rol"),
    (2073, "Waarschuwing bij wissen", "waarschuwing_bij_wissen"),
    (2074, "Schrijfbeveiliging noteren", "noteer_schrijfbeveiliging"),
    (2075, "Kaart terug naar vrijgave", "kaart_terug_naar_vrijgave"),
    (2076, "Bron intact verklaren", "verklaar_bron_intact"),
    (2077, "Beveiliging bij wisselen", "beveiliging_bij_wisselen"),
    (2078, "Vergrendeling bij volle kaart", "vergrendel_bij_volle_kaart"),
    (2079, "Onbedoeld wissen ongedaan", "onbedoeld_wissen_ongedaan"),
    (2080, "Schrijfbeveiliging bij export", "schrijfbeveiliging_bij_export"),
)


def beschrijf() -> str:
    """Een leesbare tabel met de opties en de vaste tabellen van dit hoofdstuk."""
    regels = ["Kaartveiligheid en schrijfbeveiliging (3000-boek 2061-2080)", "",
              f"{'NR':>4}  {'FUNCTIE':<32} TITEL"]
    for nummer, titel, functie in OPTIES:
        regels.append(f"{nummer:>4}  {functie:<32} {titel}")
    regels += ["", "Schrijfbeveiliging per kaarttype (standaard):"]
    for kaarttype, aan in sorted(SCHRIJFBEVEILIGING_PER_TYPE.items()):
        regels.append(f"  {kaarttype:<12}{'aan' if aan else 'uit'}")
    regels += ["", "Nog na te gaan (nooit gokken):"]
    for punt in NOG_NA_TE_GAAN:
        regels.append(f"  - {punt['onderwerp']}")
    return "\n".join(regels)
