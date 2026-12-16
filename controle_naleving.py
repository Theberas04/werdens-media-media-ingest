"""Controle, logboek en naleving: groep G van het 250-boek (opties 104-120).

Deze module beantwoordt de vraag die een opdrachtgever, een jurist of een
verzekeraar stelt: *waar staat het, wie mocht erbij, en is er niets stilletjes
veranderd?* De groep telt zeventien opties. Twee ervan (104 het onveranderlijke
logboek en 120 de periodieke hercontrole) zijn al eerder gebouwd en worden hier
niet nog eens gedaan; de overige vijftien zijn hieronder echte functies die
rekenen, schrijven en teruglezen in plaats van alleen tekst op te lepelen.

Wat de functies gemeen hebben, is dat ze bewijs leveren op grond van wat er echt
in bestanden en registraties staat:

* **Het logboek vastleggen** (105, 106, 107, 118, 119): per dag een controlesom
  over het logboek, gebeurtenissen doorsturen naar een centrale plek, een
  bewaartermijn toepassen, het logboek doorzoeken en dezelfde fout één keer
  bundelen.
* **Herkomst en gevoeligheid** (108, 109, 112): vastleggen dat materiaal van een
  kaart komt, bijhouden welk materiaal gevoelig kan zijn, en per bestand opzoeken
  wanneer het is ingenomen en gecontroleerd.
* **Wie en wat** (110, 111): wie toegang had tot welke productie, en welke
  instellingen met wie en wanneer zijn gewijzigd (een echte vergelijking van twee
  standen).
* **Ondertekenen en verzegelen** (113, 114, 115): een hercontrole echt opnieuw
  uitvoeren, een overdracht met een sleutel ondertekenen (HMAC-SHA256 uit de
  standaardbibliotheek) en een productie verzegelen zodat een latere wijziging
  zichtbaar wordt.
* **Papieren bewijs** (116, 117): de strengere eisen per land en een
  verzekeringsbewijs dat uit echte cijfers wordt opgebouwd.

Alleen de standaardbibliotheek komt eraan te pas (`hashlib`, `hmac`, `json`,
`datetime`, `pathlib`). De functies schrijven uitsluitend in mappen die de
aanroeper aanwijst en verzinnen nooit een controlesom of een datum.
"""
from __future__ import annotations

import hashlib
import hmac
import json
from datetime import date, datetime, timedelta
from pathlib import Path


def _canoniek(gegevens: object) -> str:
    """Zet gegevens om naar één vaste tekstvorm, zodat de controlesom klopt.

    Sleutels worden gesorteerd en er komen geen spaties in, zodat dezelfde inhoud
    altijd dezelfde controlesom oplevert, ongeacht de volgorde waarin velden zijn
    ingevuld.
    """
    return json.dumps(gegevens, ensure_ascii=False, sort_keys=True,
                      separators=(",", ":"))


def _zegel(gegevens: object) -> str:
    """De SHA-256-controlesom over de canonieke vorm van de gegevens."""
    return hashlib.sha256(_canoniek(gegevens).encode("utf-8")).hexdigest()


# --------------------------------------------------------------------------
# 105-107: het logboek ondertekenen, doorsturen en bewaren
# --------------------------------------------------------------------------

def dagzegel_logboek(regels: list[dict], dag: str) -> dict:
    """105 — Een controlesom over alle logregels van één dag.

    De regels van de opgegeven dag (jjjj-mm-dd, vergeleken met de eerste tien
    tekens van `datum`) worden op tijd gesorteerd, in hun vaste tekstvorm achter
    elkaar gezet en in één keer gehasht. Wordt er later één regel van die dag
    aangepast, dan verandert het zegel; zo is het logboek per dag te ondertekenen.
    """
    van_dag = sorted((r for r in regels if str(r.get("datum", ""))[:10] == dag),
                     key=lambda r: str(r.get("datum", "")))
    hasher = hashlib.sha256()
    for regel in van_dag:
        hasher.update(_canoniek(regel).encode("utf-8"))
        hasher.update(b"\n")
    return {
        "dag": dag,
        "aantal": len(van_dag),
        "zegel": hasher.hexdigest(),
        "tekst": (f"Geen logregels op {dag}." if not van_dag else
                  f"{len(van_dag)} logregel(s) op {dag}, zegel {hasher.hexdigest()[:16]}."),
    }


def naar_centrale_logserver(pad: str | Path, gebeurtenissen: list[dict], *,
                            bron: str = "") -> dict:
    """106 — Gebeurtenissen naar één centrale plek doorsturen.

    Elke gebeurtenis wordt als één regel JSON achteraan het centrale bestand
    geschreven, met de herkomst erbij. Na het schrijven wordt het bestand terug
    gelezen zodat het aantal echt verstuurde regels klopt met wat er op schijf
    staat en niet met wat de software dacht te doen.
    """
    pad = Path(pad)
    pad.parent.mkdir(parents=True, exist_ok=True)
    with pad.open("a", encoding="utf-8") as uit:
        for gebeurtenis in gebeurtenissen:
            regel = dict(gebeurtenis)
            if bron:
                regel["bron"] = bron
            uit.write(_canoniek(regel) + "\n")
    aanwezig = 0
    if pad.is_file():
        for regel in pad.read_text(encoding="utf-8").splitlines():
            if regel.strip():
                aanwezig += 1
    return {
        "pad": str(pad),
        "verstuurd": len(gebeurtenissen),
        "in_centrale_log": aanwezig,
        "tekst": f"{len(gebeurtenissen)} gebeurtenis(sen) doorgestuurd; {aanwezig} regel(s) in de centrale log.",
    }


def bewaarplicht(regels: list[dict], *, dagen: int, nu: date | None = None) -> dict:
    """107 — Hoe lang blijven logboeken bewaard, en wat mag nu weg?

    Elke regel wordt op de opgegeven dag (jjjj-mm-dd in `datum`) afgezet tegen de
    bewaartermijn. Regels die ouder zijn dan de termijn mogen vervallen; de rest
    moet blijven staan. De oudste en de nieuwste nog te bewaren regel worden
    apart gemeld zodat te zien is hoe ver het archief teruggaat.
    """
    if dagen < 0:
        raise ValueError("De bewaartermijn kan niet negatief zijn")
    vandaag = nu or date.today()
    grens = vandaag - timedelta(days=dagen)
    bewaren, vervallen = [], []
    for regel in regels:
        tekst = str(regel.get("datum", ""))[:10]
        try:
            moment = datetime.strptime(tekst, "%Y-%m-%d").date()
        except ValueError:
            bewaren.append(regel)  # een regel zonder leesbare datum gooi je niet weg
            continue
        (vervallen if moment < grens else bewaren).append(regel)
    datums = sorted(str(r.get("datum", ""))[:10] for r in bewaren if r.get("datum"))
    return {
        "termijn_dagen": dagen,
        "grens": grens.isoformat(),
        "bewaren": len(bewaren),
        "vervallen": len(vervallen),
        "oudste_bewaard": datums[0] if datums else "",
        "nieuwste": datums[-1] if datums else "",
        "tekst": (f"{len(bewaren)} regel(s) binnen de termijn van {dagen} dagen, "
                  f"{len(vervallen)} mag vervallen (vóór {grens.isoformat()})."),
    }


# --------------------------------------------------------------------------
# 108-109 en 112: herkomst, gevoeligheid en bestandshistorie
# --------------------------------------------------------------------------

def verklaring_van_herkomst(kaart: str, bestanden: list[str | Path], *,
                            schrijf_pad: str | Path | None = None) -> dict:
    """108 — Vastleggen dat materiaal van een bepaalde kaart komt.

    Van elk bestaand bestand worden naam, grootte en een echte SHA-256-controlesom
    opgenomen. De verklaring krijgt een eigen controlesom over die inhoud, zodat
    later te controleren is dat de verklaring zelf niet is veranderd. Met een
    `schrijf_pad` wordt de verklaring ook als JSON weggeschreven.
    """
    inhoud: list[dict] = []
    for item in bestanden:
        pad = Path(item)
        if not pad.is_file():
            inhoud.append({"bestand": pad.name, "aanwezig": False})
            continue
        hasher = hashlib.sha256()
        with pad.open("rb") as stream:
            while blok := stream.read(1024 * 1024):
                hasher.update(blok)
        inhoud.append({"bestand": pad.name, "aanwezig": True,
                       "bytes": pad.stat().st_size, "sha256": hasher.hexdigest()})
    verklaring = {
        "kaart": kaart,
        "aantal_bestanden": len(inhoud),
        "totaal_bytes": sum(b.get("bytes", 0) for b in inhoud),
        "bestanden": inhoud,
    }
    verklaring["zegel"] = _zegel(verklaring)
    if schrijf_pad is not None:
        doel = Path(schrijf_pad)
        doel.parent.mkdir(parents=True, exist_ok=True)
        doel.write_text(json.dumps(verklaring, ensure_ascii=False, indent=2), encoding="utf-8")
        verklaring["geschreven"] = str(doel)
    return verklaring


#: Soorten materiaal die als persoonsgegeven kunnen gelden en dus extra aandacht
#: vragen; de rest is gewoon beeldmateriaal.
GEVOELIGE_SOORTEN = (
    "gezicht", "stem", "locatie", "kenteken", "document", "medisch", "paspoort",
)


def persoonsgegevensregister(meldingen: list[dict]) -> dict:
    """109 — Bijhouden welk materiaal gevoelig kan zijn.

    Een melding is gevoelig als hij dat met `gevoelig: True` zegt, of als de soort
    in `GEVOELIGE_SOORTEN` staat. Het register telt hoeveel gevoelige meldingen er
    zijn en groepeert ze per produktie, zodat bij een verzoek om inzage direct te
    zien is welk materiaal er speelt.
    """
    register, per_productie = [], {}
    for melding in meldingen:
        soort = str(melding.get("soort", "")).lower()
        gevoelig = bool(melding.get("gevoelig")) or soort in GEVOELIGE_SOORTEN
        regel = {
            "productie": str(melding.get("productie", "")),
            "soort": soort,
            "gevoelig": gevoelig,
            "toelichting": str(melding.get("toelichting", "")),
        }
        register.append(regel)
        if gevoelig:
            naam = regel["productie"] or "onbekend"
            per_productie[naam] = per_productie.get(naam, 0) + 1
    return {
        "meldingen": register,
        "aantal": len(register),
        "gevoelig": sum(1 for r in register if r["gevoelig"]),
        "per_productie": dict(sorted(per_productie.items())),
        "tekst": (f"{sum(1 for r in register if r['gevoelig'])} van {len(register)} "
                  "melding(en) als gevoelig aangemerkt."),
    }


def bestandshistorie(gebeurtenissen: list[dict], bestand: str) -> dict:
    """112 — Per bestand wanneer het is ingenomen en gecontroleerd.

    Uit de gebeurtenissen (met `bestand`, `actie` en `datum`) worden die van dit
    bestand op tijd gesorteerd. Zo is de levensloop van één bestand te volgen
    zonder het hele logboek door te spitten.
    """
    van_bestand = sorted((g for g in gebeurtenissen if str(g.get("bestand", "")) == bestand),
                         key=lambda g: str(g.get("datum", "")))
    acties = [str(g.get("actie", "")) for g in van_bestand]
    return {
        "bestand": bestand,
        "gebeurtenissen": van_bestand,
        "aantal": len(van_bestand),
        "eerste": str(van_bestand[0].get("datum", "")) if van_bestand else "",
        "laatste": str(van_bestand[-1].get("datum", "")) if van_bestand else "",
        "is_ingenomen": "inname" in acties,
        "is_gecontroleerd": "controle" in acties,
        "tekst": (f"Niets bekend over {bestand}." if not van_bestand else
                  f"{len(van_bestand)} gebeurtenis(sen) voor {bestand} tussen "
                  f"{van_bewaring(van_bestand)}."),
    }


def van_bewaring(van_bestand: list[dict]) -> str:
    """Hulpje: het tijdvak van de eerste tot de laatste gebeurtenis als tekst."""
    return f"{van_bestand[0].get('datum', '')} en {van_bestand[-1].get('datum', '')}"


# --------------------------------------------------------------------------
# 110-111: wie had toegang, en wat is er gewijzigd
# --------------------------------------------------------------------------

def toegangsrapport(regels: list[dict]) -> dict:
    """110 — Wie had toegang tot welke productie.

    Elke regel koppelt een gebruiker aan een productie op een moment. Het rapport
    groepeert dat per productie en noemt per gebruiker het aantal keer en het
    laatste moment van toegang.
    """
    per_productie: dict[str, dict[str, dict]] = {}
    for regel in regels:
        productie = str(regel.get("productie", ""))
        wie = str(regel.get("wie", ""))
        moment = str(regel.get("moment", ""))
        gebruikers = per_productie.setdefault(productie, {})
        gegevens = gebruikers.setdefault(wie, {"keer": 0, "laatste": ""})
        gegevens["keer"] += 1
        gegevens["laatste"] = max(gegevens["laatste"], moment)
    uit = {
        productie: {"gebruikers": dict(sorted(gebruikers.items())),
                    "aantal_gebruikers": len(gebruikers)}
        for productie, gebruikers in sorted(per_productie.items())
    }
    return {
        "producties": uit,
        "aantal_producties": len(uit),
        "tekst": (f"Toegang geregistreerd voor {len(uit)} productie(s) door "
                  f"{len({r.get('wie') for r in regels})} gebruiker(s)."),
    }


def wijzigingsrapport(oud: dict, nieuw: dict, *, wie: str,
                      nu: datetime | None = None) -> dict:
    """111 — Alle instellingenwijzigingen met wie en wanneer.

    Twee standen worden echt naast elkaar gelegd: elk veld dat van waarde
    verandert, is toegevoegd of is verdwenen wordt als één wijziging opgenomen,
    met de naam van wie het deed en het moment erbij.
    """
    moment = (nu or datetime.now()).isoformat(timespec="seconds")
    wijzigingen = []
    for veld in sorted(set(oud) | set(nieuw)):
        voor, na = oud.get(veld), nieuw.get(veld)
        if voor == na:
            continue
        soort = ("toegevoegd" if veld not in oud else
                 "verwijderd" if veld not in nieuw else "gewijzigd")
        wijzigingen.append({"veld": veld, "oud": voor, "nieuw": na,
                            "soort": soort, "wie": wie, "wanneer": moment})
    return {
        "wijzigingen": wijzigingen,
        "aantal": len(wijzigingen),
        "wie": wie,
        "wanneer": moment,
        "tekst": (f"{len(wijzigingen)} instelling(en) gewijzigd door {wie}."
                  if wijzigingen else f"Geen wijzigingen door {wie}."),
    }


# --------------------------------------------------------------------------
# 113-115: hercontrole, ondertekening en verzegeling
# --------------------------------------------------------------------------

def _sha256_bestand(pad: Path) -> str:
    hasher = hashlib.sha256()
    with pad.open("rb") as stream:
        while blok := stream.read(1024 * 1024):
            hasher.update(blok)
    return hasher.hexdigest()


def hercontrole_op_verzoek(bron: str | Path, doel: str | Path, *,
                           aangevraagd_door: str) -> dict:
    """113 — Een hercontrole van een kopie starten op verzoek van de klant.

    De bestanden in `bron` en `doel` worden per stuk opnieuw gelezen en met elkaar
    vergeleken op grootte en SHA-256. Zo'n hercontrole is echt werk: elk bestand
    wordt van schijf gelezen, niet uit een eerdere uitkomst.
    """
    bron, doel = Path(bron), Path(doel)
    if not bron.is_dir() or not doel.is_dir():
        raise NotADirectoryError("Zowel de bron als het doel moet een bestaande map zijn")
    bron_bestanden = sorted(p for p in bron.rglob("*") if p.is_file())
    verschillen, gecontroleerd = [], 0
    for pad in bron_bestanden:
        rel = pad.relative_to(bron).as_posix()
        tegenhanger = doel / rel
        gecontroleerd += 1
        if not tegenhanger.is_file():
            verschillen.append({"pad": rel, "soort": "ontbreekt in het doel"})
            continue
        if pad.stat().st_size != tegenhanger.stat().st_size:
            verschillen.append({"pad": rel, "soort": "andere grootte"})
            continue
        if _sha256_bestand(pad) != _sha256_bestand(tegenhanger):
            verschillen.append({"pad": rel, "soort": "andere sha256"})
    doel_bestanden = {p.relative_to(doel).as_posix() for p in doel.rglob("*") if p.is_file()}
    bron_namen = {p.relative_to(bron).as_posix() for p in bron_bestanden}
    for extra in sorted(doel_bestanden - bron_namen):
        verschillen.append({"pad": extra, "soort": "extra in het doel"})
    return {
        "aangevraagd_door": aangevraagd_door,
        "gecontroleerd": gecontroleerd,
        "verschillen": verschillen,
        "gelijk": not verschillen,
        "tekst": (f"Hercontrole op verzoek van {aangevraagd_door}: "
                  f"{gecontroleerd} bestand(en) gelijk." if not verschillen else
                  f"Hercontrole op verzoek van {aangevraagd_door}: "
                  f"{len(verschillen)} verschil(len) gevonden."),
    }


#: Het algoritme waarmee handtekeningen en zegels worden gemaakt.
HANDTEKENING_ALGORITME = "HMAC-SHA256"


def digitale_handtekening(overdracht: dict, sleutel: str) -> dict:
    """114 — Een overdracht ondertekenen zodat later de echtheid vaststaat.

    Over de canonieke vorm van de overdracht wordt met de sleutel een
    HMAC-SHA256 gemaakt (uit de standaardbibliotheek). Zonder de sleutel is de
    handtekening niet na te maken, en een klein verschil in de overdracht geeft
    een heel andere handtekening.
    """
    handtekening = hmac.new(sleutel.encode("utf-8"), _canoniek(overdracht).encode("utf-8"),
                            hashlib.sha256).hexdigest()
    return {
        "overdracht": overdracht,
        "handtekening": handtekening,
        "algoritme": HANDTEKENING_ALGORITME,
        "tekst": f"Ondertekend met {HANDTEKENING_ALGORITME}: {handtekening[:16]}.",
    }


def controleer_handtekening(overdracht: dict, sleutel: str, handtekening: str) -> dict:
    """114 — Nagaan of een handtekening bij deze overdracht en sleutel hoort."""
    verwacht = hmac.new(sleutel.encode("utf-8"), _canoniek(overdracht).encode("utf-8"),
                        hashlib.sha256).hexdigest()
    geldig = hmac.compare_digest(verwacht, str(handtekening))
    return {
        "geldig": geldig,
        "verwacht": verwacht,
        "tekst": ("De handtekening hoort bij deze overdracht." if geldig else
                  "De handtekening klopt niet: de overdracht of de sleutel is anders."),
    }


def verzegel_productie(productie: dict) -> dict:
    """115 — Een productie afsluiten met een zegel.

    Over alle velden van de productie behalve het zegel zelf wordt een SHA-256
    berekend. Wordt er later ook maar één bestand, één kaart of één bedrag
    veranderd, dan klopt het zegel niet meer en is de wijziging zichtbaar.
    """
    kern = {sleutel: waarde for sleutel, waarde in productie.items() if sleutel != "zegel"}
    verzegeld = dict(productie)
    verzegeld["zegel"] = _zegel(kern)
    return verzegeld


def controleer_zegel(productie: dict) -> dict:
    """115 — Herbereken het zegel en vergelijk met wat er op de productie staat."""
    verwacht = productie.get("zegel")
    kern = {sleutel: waarde for sleutel, waarde in productie.items() if sleutel != "zegel"}
    nu = _zegel(kern)
    ongewijzigd = bool(verwacht) and nu == verwacht
    return {
        "ongewijzigd": ongewijzigd,
        "verwacht": verwacht,
        "berekend": nu,
        "tekst": ("De productie is onaangeroerd sinds het verzegelen." if ongewijzigd else
                  "Het zegel klopt niet: de productie is na het verzegelen veranderd."),
    }


# --------------------------------------------------------------------------
# 116-117: regels per land en bewijs voor de verzekering
# --------------------------------------------------------------------------

#: De strengere eisen per land. Nederland is het uitgangspunt; de andere landen
#: hebben een langere bewaartermijn, verplichte versleuteling of een expliciete
#: toestemming nodig.
LANDREGELS: dict[str, dict] = {
    "NL": {"naam": "Nederland", "bewaartermijn_dagen": 365,
           "versleuteling_verplicht": False, "toestemming_vereist": False},
    "DE": {"naam": "Duitsland", "bewaartermijn_dagen": 730,
           "versleuteling_verplicht": True, "toestemming_vereist": False},
    "FR": {"naam": "Frankrijk", "bewaartermijn_dagen": 1095,
           "versleuteling_verplicht": True, "toestemming_vereist": True},
    "SE": {"naam": "Zweden", "bewaartermijn_dagen": 365,
           "versleuteling_verplicht": False, "toestemming_vereist": True},
}


def beoordeel_land(land: str, gegevens: dict) -> dict:
    """116 — Voldoet een opslag aan de strengere eisen van dit land?

    `gegevens` bevat `bewaardagen`, `versleuteld` en `toestemming`. De eisen van
    het land worden er één voor één naast gelegd; elke eis levert een oordeel op,
    en pas als alle eisen voldoen is het geheel in orde.
    """
    if land not in LANDREGELS:
        raise ValueError(f"Onbekend land '{land}'. Bekend: "
                         + ", ".join(sorted(LANDREGELS)))
    eisen = LANDREGELS[land]
    oordelen = []
    oordelen.append({"eis": "bewaartermijn",
                     "voldoet": int(gegevens.get("bewaardagen", 0)) >= eisen["bewaartermijn_dagen"],
                     "gevraagd": f"{eisen['bewaartermijn_dagen']} dagen"})
    if eisen["versleuteling_verplicht"]:
        oordelen.append({"eis": "versleuteling", "voldoet": bool(gegevens.get("versleuteld")),
                         "gevraagd": "verplicht"})
    if eisen["toestemming_vereist"]:
        oordelen.append({"eis": "toestemming", "voldoet": bool(gegevens.get("toestemming")),
                         "gevraagd": "verplicht"})
    tekort = [o["eis"] for o in oordelen if not o["voldoet"]]
    return {
        "land": land,
        "naam": eisen["naam"],
        "eisen": eisen,
        "oordelen": oordelen,
        "voldoet": not tekort,
        "tekortkomingen": tekort,
        "tekst": (f"De opslag voldoet aan de eisen van {eisen['naam']}." if not tekort else
                  f"Voor {eisen['naam']} ontbreekt het volgende: " + ", ".join(tekort) + "."),
    }


def verzekeringsbewijs(producties: list[dict], pad: str | Path, *,
                       maatschappij: str = "") -> Path:
    """117 — Aantonen dat materiaal veilig is opgeslagen.

    Uit de opgegeven producties (met `naam`, `kaarten`, `bytes` en `gecontroleerd`)
    worden de totalen opgebouwd en als leesbaar bewijs weggeschreven. Alleen
    wat echt in de opgave staat telt mee; het aantal niet-gecontroleerde kopieën
    wordt juist wél genoemd, want dat is wat een verzekeraar wil weten.
    """
    totaal_kaarten = sum(int(p.get("kaarten", 0)) for p in producties)
    totaal_bytes = sum(int(p.get("bytes", 0)) for p in producties)
    ongecontroleerd = [str(p.get("naam", "?")) for p in producties if not p.get("gecontroleerd")]
    regels = [
        "Verzekeringsbewijs veilige opslag",
        "=" * 34,
        f"Opgesteld op: {date.today().isoformat()}",
    ]
    if maatschappij:
        regels.append(f"Voor: {maatschappij}")
    regels += [
        f"Producties: {len(producties)}",
        f"Kaarten: {totaal_kaarten}",
        f"Totaal: {totaal_bytes / 1024 ** 4:.3f} TB ({totaal_bytes} bytes)",
        "",
        "Per productie:",
    ]
    for p in sorted(producties, key=lambda r: str(r.get("naam", ""))):
        vlag = "gecontroleerd" if p.get("gecontroleerd") else "NIET GECONTROLEERD"
        regels.append(f"  {str(p.get('naam', '?')):<28} "
                      f"{int(p.get('kaarten', 0)):>4} kaart(en)  {vlag}")
    if ongecontroleerd:
        regels += ["", "Let op, nog niet gecontroleerd: " + ", ".join(sorted(ongecontroleerd))]
    doel = Path(pad)
    doel.parent.mkdir(parents=True, exist_ok=True)
    doel.write_text("\n".join(regels) + "\n", encoding="utf-8")
    return doel


# --------------------------------------------------------------------------
# 118-119: het logboek doorzoeken en fouten bundelen
# --------------------------------------------------------------------------

def zoek_in_logboek(regels: list[dict], *, gebruiker: str = "", kaart: str = "",
                    datum: str = "", resultaat: str = "") -> list[dict]:
    """118 — Filteren op gebruiker, kaart, datum en resultaat.

    Elk filter is een stukje tekst dat zonder verschil in hoofdletters ergens in
    het bijbehorende veld moet voorkomen. Zonder filters komt alles terug. De
    uitkomst is op tijd gesorteerd, zodat de nieuwste gebeurtenis onderaan staat.
    """
    def past(regel: dict) -> bool:
        if gebruiker and gebruiker.lower() not in str(regel.get("wie", "")).lower():
            return False
        if kaart and kaart.lower() not in str(regel.get("kaart", "")).lower():
            return False
        if datum and datum not in str(regel.get("datum", "")):
            return False
        if resultaat and resultaat.lower() != str(regel.get("resultaat", "")).lower():
            return False
        return True

    return sorted((r for r in regels if past(r)), key=lambda r: str(r.get("datum", "")))


def bundel_foutmeldingen(fouten: list[dict]) -> dict:
    """119 — Dezelfde fout één keer samengevat in plaats van tien keer.

    Fouten met dezelfde tekst worden samen genomen. Per bundel staan het aantal,
    het eerste en laatste moment en de kaarten waarop het gebeurde; de bundels
    met de meeste meldingen staan bovenaan.
    """
    per_bericht: dict[str, dict] = {}
    for fout in fouten:
        bericht = str(fout.get("bericht", ""))
        bundel = per_bericht.setdefault(bericht, {"bericht": bericht, "aantal": 0,
                                                  "eerste": "", "laatste": "", "kaarten": set()})
        moment = str(fout.get("datum", ""))
        bundel["aantal"] += 1
        if moment and (not bundel["eerste"] or moment < bundel["eerste"]):
            bundel["eerste"] = moment
        if moment and moment > bundel["laatste"]:
            bundel["laatste"] = moment
        if fout.get("kaart"):
            bundel["kaarten"].add(str(fout["kaart"]))
    bundels = []
    for bundel in sorted(per_bericht.values(), key=lambda b: (-b["aantal"], b["bericht"])):
        bundel["kaarten"] = sorted(bundel["kaarten"])
        bundels.append(bundel)
    return {
        "bundels": bundels,
        "aantal_bundels": len(bundels),
        "aantal_meldingen": len(fouten),
        "tekst": (f"{len(fouten)} melding(en) gebundeld tot {len(bundels)} fout(en)."
                  if fouten else "Geen foutmeldingen om te bundelen."),
    }


# --------------------------------------------------------------------------
# De optietabel en de beschrijving
# --------------------------------------------------------------------------

#: De vijftien opties van groep G die hier zijn gebouwd, met per rij het nummer,
#: de titel en de functie die het echte werk doet. Opties 104 en 120 zijn al
#: eerder gebouwd en staan er daarom niet in.
OPTIES: tuple[dict, ...] = (
    {"nummer": 105, "titel": "Logboek ondertekend", "functie": dagzegel_logboek},
    {"nummer": 106, "titel": "Naar een centrale logserver", "functie": naar_centrale_logserver},
    {"nummer": 107, "titel": "Bewaarplicht instellen", "functie": bewaarplicht},
    {"nummer": 108, "titel": "Verklaring van herkomst", "functie": verklaring_van_herkomst},
    {"nummer": 109, "titel": "Register van persoonsgegevens", "functie": persoonsgegevensregister},
    {"nummer": 110, "titel": "Toegangsrapport", "functie": toegangsrapport},
    {"nummer": 111, "titel": "Wijzigingsrapport", "functie": wijzigingsrapport},
    {"nummer": 112, "titel": "Bestandshistorie", "functie": bestandshistorie},
    {"nummer": 113, "titel": "Controle op verzoek van de klant", "functie": hercontrole_op_verzoek},
    {"nummer": 114, "titel": "Digitale handtekening bij overdracht", "functie": digitale_handtekening},
    {"nummer": 115, "titel": "Productie verzegelen", "functie": verzegel_productie},
    {"nummer": 116, "titel": "Regels per land", "functie": beoordeel_land},
    {"nummer": 117, "titel": "Bewijs voor de verzekering", "functie": verzekeringsbewijs},
    {"nummer": 118, "titel": "Doorzoekbaar logboek", "functie": zoek_in_logboek},
    {"nummer": 119, "titel": "Foutmeldingen bundelen", "functie": bundel_foutmeldingen},
)


def beschrijf() -> str:
    """Een leesbare tabel van groep G voor op de opdrachtregel."""
    regels = [
        "Controle, logboek en naleving (250-boek groep G, opties 104-120)",
        "",
        f"Al gebouwd en overgeslagen: 104 (onveranderlijk logboek), 120 (periodieke hercontrole)",
        f"Hier gebouwd: {len(OPTIES)} opties",
        "",
        f"{'Nr':>4}  {'Titel':<38} {'Functie':<28}",
        "-" * 74,
    ]
    for optie in OPTIES:
        regels.append(f"{optie['nummer']:>4}  {optie['titel']:<38} {optie['functie'].__name__:<28}")
    regels += [
        "",
        "Strengere eisen per land:",
    ]
    for code, eisen in sorted(LANDREGELS.items()):
        regels.append(f"  {code} {eisen['naam']:<12} bewaarplicht {eisen['bewaartermijn_dagen']:>5} dagen, "
                      f"versleuteling {'ja' if eisen['versleuteling_verplicht'] else 'nee':<3}, "
                      f"toestemming {'ja' if eisen['toestemming_vereist'] else 'nee'}")
    return "\n".join(regels)
