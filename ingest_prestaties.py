"""Ingest-prestaties en schrijven: groep B van het 250-boek (opties 20-36).

Deze groep gaat over hoe *snel* en hoe *zeker* een ingest verloopt: waar de eerste
kopie naartoe gaat, welke voorrang de software krijgt, of een half afgeronde ingest
op een ander werkstation verder kan, en of het leespatroon van de kaart te verbeteren
is.

Een groot deel van deze groep is al eerder gebouwd en zit in ``werdens_media_ingest``:
parallelle stromen (20), de buffergrootte (21), de doorvoermeting per schijf (23),
de temperatuurbewaking (24), pauzeren en doorgaan (25), de bestandsvolgorde (27),
het vooraf inventariseren (28), de tussenstand (29), het direct schrijven (32), de
melding van een trage kaart (33), het doorvoerplafond (34), de bestandsteller (35)
en het herstel zonder dataverlies (36). Die worden hier niet overgedaan.

Wat hier nieuw bij komt, zijn de vier opties die nog openstonden:

* **22 — Netwerkopslag als eerste kopie.** Reken vooraf uit welke bestemming eerst
  gaat en hoe lang elke stap duurt, op grond van de opgegeven doorvoer; kijk of het
  netwerkpad echt beschrijfbaar is en of de eerste kopie sneller klaar is dan de SSD.
* **26 — Procesprioriteit.** Zet de ingest vóór op andere taken door de prioriteit van
  het proces echt te verzetten (``os.setpriority``) en te lezen wat er werkelijk staat.
* **30 — Overnemen op een tweede machine.** Vergelijk de bron met de tussenkopie op het
  tweede werkstation, bepaal wat nog rest en hoe lang dat nog duurt bij de doorvoer
  van die machine.
* **31 — Leespatroon optimaliseren.** Bepaal de volgorde waarin de kaart het minst
  heen en weer hoeft te zoeken, en meet met echte blokgroottes hoe snel een bestand
  sequentieel leest.

Alles rekent met echte getallen die de aanroeper meegeeft; waar iets niet te bepalen
is, zegt de software dat in plaats van een getal te verzinnen.
"""
from __future__ import annotations

import os
import shutil
import time
from pathlib import Path

#: Reserveruimte die op een bestemming vrij moet blijven voordat de ingest begint.
RESERVE_BYTES = 64 * 1024 * 1024


def _seconden(bytes_: int | float, mbps: float | None) -> float | None:
    """Hoe lang duurt het schrijven van `bytes_` bij `mbps` MB/s? None als onbekend."""
    if not isinstance(mbps, (int, float)) or mbps <= 0:
        return None
    return bytes_ / (mbps * 1024 * 1024)


def _duur(seconden: float | None) -> str:
    """Zet een aantal seconden om in leesbare uren, minuten en seconden."""
    if seconden is None:
        return "onbekend"
    totaal = int(round(seconden))
    uren, rest = divmod(totaal, 3600)
    minuten, seconden_rest = divmod(rest, 60)
    if uren:
        return f"{uren} u {minuten:02d} m {seconden_rest:02d} s"
    return f"{minuten} m {seconden_rest:02d} s"


# --------------------------------------------------------------------------
# 22 — Netwerkopslag als eerste kopie
# --------------------------------------------------------------------------

def netwerk_eerste_kopie(totaal_bytes: int, *, netwerk: dict,
                         ssd_schijven: list[dict],
                         reserve_bytes: int = RESERVE_BYTES) -> dict:
    """22 — Plan de ingest met de netwerkopslag als eerste kopie.

    `netwerk` is één bestemming (``{"naam", "mbps", "pad"?}``), `ssd_schijven` zijn de
    SSD's die daarna volgen. De eerste kopie gaat naar de netwerkopslag, zodat er
    meteen een veilige kopie staat; daarna wordt elke SSD één voor één gevuld.

    De functie rekent per bestemming de schrijftijd uit op grond van de opgegeven
    doorvoer, telt die op tot een tijdlijn, en kijkt — als er een `pad` is opgegeven —
    of dat pad echt beschrijfbaar is en of deze draaidag er nog op past. Is de
    netwerkopslag niet sneller dan de SSD's, dan zegt de functie dat met zoveel
    woorden: dan schiet de eerste kopie niet op.
    """
    if totaal_bytes < 0:
        raise ValueError("Het aantal bytes kan niet negatief zijn")

    doelen = [("netwerk", netwerk)] + [("ssd", schijf) for schijf in ssd_schijven]
    plan: list[dict] = []
    cumulatief = 0.0
    onbekend = False
    for soort, doel in doelen:
        naam = str(doel.get("naam", "?"))
        mbps = doel.get("mbps")
        seconden = _seconden(totaal_bytes, mbps)
        if seconden is None:
            onbekend = True
            plan.append({"soort": soort, "naam": naam, "mbps": mbps,
                         "seconden": None, "voltooid_na": None})
        else:
            cumulatief += seconden
            plan.append({"soort": soort, "naam": naam, "mbps": mbps,
                         "seconden": round(seconden, 1), "voltooid_na": round(cumulatief, 1)})

    eerste_kopie = plan[0]["seconden"]
    totaal_seconden = None if onbekend else round(cumulatief, 1)

    # Controle van het netwerkpad, als de aanroeper er een heeft opgegeven.
    pad = netwerk.get("pad")
    ruimte: dict = {"pad": str(pad) if pad else "", "beschrijfbaar": None,
                    "vrij_bytes": None, "past": None}
    if pad and Path(pad).is_dir():
        ruimte["beschrijfbaar"] = os.access(pad, os.W_OK)
        try:
            vrij = shutil.disk_usage(pad).free
            ruimte["vrij_bytes"] = vrij
            ruimte["past"] = totaal_bytes <= vrij - reserve_bytes
        except OSError as fout:
            ruimte["fout"] = str(fout)

    snelste_ssd = max((schijf.get("mbps") or 0) for schijf in ssd_schijven) if ssd_schijven else 0
    waarschuwing = ""
    netwerk_mbps = netwerk.get("mbps")
    if isinstance(netwerk_mbps, (int, float)) and netwerk_mbps <= snelste_ssd:
        waarschuwing = ("De netwerkopslag is niet sneller dan de SSD's; de eerste kopie "
                        "schiet dan niet op. Kies een snellere server of laat de SSD's "
                        "voorgaan.")

    return {
        "nummer": 22,
        "totaal_bytes": totaal_bytes,
        "plan": plan,
        "eerste_kopie_seconden": eerste_kopie,
        "totaal_seconden": totaal_seconden,
        "ruimte": ruimte,
        "waarschuwing": waarschuwing,
        "tekst": (f"Eerst naar {plan[0]['naam']} ({_duur(eerste_kopie)}), daarna "
                  f"{len(ssd_schijven)} SSD('s); alles bij elkaar {_duur(totaal_seconden)}."),
    }


# --------------------------------------------------------------------------
# 26 — Procesprioriteit
# --------------------------------------------------------------------------

#: Van de laagste naar de hoogste voorrang, met de bijbehorende nice-waarde. Een
#: lagere nice-waarde betekent meer voorrang; onder nul vraagt om beheerdersrechten.
PRIORITEITEN: dict[str, int] = {
    "zeerlaag": 19,
    "laag": 10,
    "normaal": 0,
    "hoog": -5,
    "kritiek": -15,
}

#: Bijkantoor-voorstel voor `ionice` per niveau: (klasse, niveau). Klasse 1 is
#: realtime, klasse 2 is best-effort.
IOPRIO: dict[str, tuple[int, int]] = {
    "zeerlaag": (2, 7),
    "laag": (2, 4),
    "normaal": (2, 1),
    "hoog": (2, 0),
    "kritiek": (1, 0),
}


def procesprioriteit(prioriteit: str = "hoog", *, toepassen: bool = True) -> dict:
    """26 — Geef de ingest voorrang op andere taken op de machine.

    De functie vertaalt een niveau (`zeerlaag`, `laag`, `normaal`, `hoog`, `kritiek`)
    naar een nice-waarde en zet die — als `toepassen` waar is — écht op dit proces met
    ``os.setpriority``. Daarna leest hij terug wat er werkelijk staat, zodat een
    mislukte poging (bijvoorbeeld zonder rechten voor een negatieve nice-waarde) niet
    als geslaagd wordt gemeld. Een negatieve nice-waarde (meer voorrang) vraagt op de
    meeste machines beheerdersrechten; dat wordt eerlijk vermeld.
    """
    if prioriteit not in PRIORITEITEN:
        raise ValueError(f"Onbekende prioriteit {prioriteit!r}; kies uit "
                         + ", ".join(PRIORITEITEN))
    doel_nice = PRIORITEITEN[prioriteit]
    klasse, niveau = IOPRIO[prioriteit]
    # os.getpriority en os.setpriority bestaan alleen op Linux en macOS. Op Windows
    # kent een proces geen nice-waarde; daar stelt de taakplanner de prioriteit in.
    # Dat eerlijk melden is beter dan omvallen.
    ondersteund = (hasattr(os, "getpriority") and hasattr(os, "setpriority")
                   and hasattr(os, "PRIO_PROCESS"))
    voor = os.getpriority(os.PRIO_PROCESS, 0) if ondersteund else None

    toegepast = False
    reden = ""
    if not ondersteund:
        reden = ("Dit systeem kent geen nice-waarde voor een proces. Op Windows stelt "
                 "de taakplanner de prioriteit in; de software meldt dat in plaats van "
                 "te doen alsof het gelukt is.")
    elif toepassen:
        try:
            os.setpriority(os.PRIO_PROCESS, 0, doel_nice)
            toegepast = True
        except PermissionError:
            reden = ("Geen rechten om deze prioriteit te zetten; een negatieve nice-waarde "
                     "vraagt om beheerdersrechten.")
        except OSError as fout:
            reden = str(fout)

    na = os.getpriority(os.PRIO_PROCESS, 0) if ondersteund else None
    return {
        "nummer": 26,
        "prioriteit": prioriteit,
        "nice_doel": doel_nice,
        "nice_voor": voor,
        "nice_na": na,
        "toegepast": toegepast,
        "reden": reden,
        "ioprio_klasse": klasse,
        "ioprio_niveau": niveau,
        "ioprio_opdracht": f"ionice -c{klasse} -n{niveau}",
        "tekst": (f"Ingest op prioriteit '{prioriteit}' (nice {doel_nice}, "
                  f"schijf 'ionice -c{klasse} -n{niveau}'); nice staat nu op {na}."
                  + ("" if toegepast or not toepassen else " " + reden)),
    }


# --------------------------------------------------------------------------
# 30 — Overnemen op een tweede machine
# --------------------------------------------------------------------------

def overnemen(bron: str | Path, tussenmap: str | Path, *, doorvoer_mbps: float,
              klein_eerst: bool = True) -> dict:
    """30 — Zet een half afgeronde ingest voort op een ander werkstation.

    `bron` is de kaartmap, `tussenmap` is de map met de tussenkopie die op het tweede
    werkstation staat. De functie vergelijkt beide: welke bestanden staan er al met de
    juiste grootte, welke ontbreken of zijn onvolledig, en hoe lang het restant nog
    duurt bij de opgegeven doorvoer van dít werkstation. Zo is de ingest over te nemen
    zonder opnieuw te beginnen.
    """
    bron = Path(bron)
    tussenmap = Path(tussenmap)
    if not bron.is_dir():
        raise NotADirectoryError(f"{bron} is geen kaartmap")

    bronbestanden = {p.relative_to(bron).as_posix(): p.stat().st_size
                     for p in bron.rglob("*") if p.is_file()}

    aanwezig: dict[str, int] = {}
    if tussenmap.is_dir():
        for p in tussenmap.rglob("*"):
            if p.is_file():
                aanwezig[p.relative_to(tussenmap).as_posix()] = p.stat().st_size

    klaar = sorted(rel for rel, grootte in bronbestanden.items()
                   if aanwezig.get(rel) == grootte)
    ontbreekt = [rel for rel, grootte in bronbestanden.items()
                 if aanwezig.get(rel) != grootte]
    if klein_eerst:
        ontbreekt.sort(key=lambda rel: (bronbestanden[rel], rel))
    else:
        ontbreekt.sort()

    rest_bytes = sum(bronbestanden[rel] for rel in ontbreekt)
    seconden = _seconden(rest_bytes, doorvoer_mbps)
    hervatpunt = ontbreekt[0] if ontbreekt else None

    return {
        "nummer": 30,
        "bron": str(bron),
        "tussenmap": str(tussenmap),
        "totaal_bestanden": len(bronbestanden),
        "klaar": klaar,
        "ontbreekt": ontbreekt,
        "rest_bytes": rest_bytes,
        "doorvoer_mbps": doorvoer_mbps,
        "seconden": None if seconden is None else round(seconden, 1),
        "hervatpunt": hervatpunt,
        "af": not ontbreekt,
        "tekst": ("Alles staat al op dit werkstation; er valt niets over te nemen."
                  if not ontbreekt else
                  f"{len(ontbreekt)} van de {len(bronbestanden)} bestanden resteren "
                  f"({rest_bytes} bytes, {_duur(seconden)}); hervatten bij {hervatpunt}."),
    }


# --------------------------------------------------------------------------
# 31 — Leespatroon optimaliseren
# --------------------------------------------------------------------------

def _normaliseer_bestanden(bestanden) -> list[dict]:
    """Maak van elke aanroepvorm (dict of (naam, start, bytes)) één vorm."""
    uit: list[dict] = []
    for stuk in bestanden:
        if isinstance(stuk, dict):
            naam = str(stuk.get("naam") or stuk.get("pad") or "?")
            start = int(stuk.get("start", 0))
            bytes_ = int(stuk.get("bytes") or stuk.get("grootte") or 0)
        else:
            naam, start, bytes_ = stuk
            naam, start, bytes_ = str(naam), int(start), int(bytes_)
        uit.append({"naam": naam, "start": start, "bytes": bytes_})
    return uit


def _zoekafstand(volgorde: list[dict]) -> int:
    """Hoeveel bytes de leeskop heen en weer moet als deze volgorde wordt gevolgd."""
    afstand = 0
    positie: int | None = None
    for stuk in volgorde:
        if positie is not None:
            afstand += abs(stuk["start"] - positie)
        positie = stuk["start"] + stuk["bytes"]
    return afstand


def leespatroon(bestanden, *, sequentieel_toegestaan: bool = True) -> dict:
    """31 — Lees de kaart sequentieel waar dat kan, zodat de leeskop niet springt.

    Elke aanroep geeft per stuk een `start` (positie op de kaart in bytes) en een
    `bytes` (lengte). De functie vergelijkt de zoekafstand van de aangeleverde
    volgorde met die van een sequentiële volgorde (op `start` gesorteerd) en kiest de
    rustigste. Laat de kaart geen sequentieel lezen toe (bijvoorbeeld door
    versnippering), dan blijft de aangeleverde volgorde staan en wordt dat gezegd.
    """
    stukken = _normaliseer_bestanden(bestanden)
    naief = list(stukken)
    sequentieel = sorted(stukken, key=lambda s: (s["start"], s["naam"]))
    afstand_gegeven = _zoekafstand(naief)
    afstand_sequentieel = _zoekafstand(sequentieel)

    if not sequentieel_toegestaan:
        return {
            "nummer": 31,
            "volgorde": [s["naam"] for s in naief],
            "zoekafstand_gegeven": afstand_gegeven,
            "zoekafstand_sequentieel": afstand_sequentieel,
            "besparing": 0,
            "sequentieel": False,
            "tekst": "Deze kaart laat geen sequentieel lezen toe; de aangeleverde "
                     "volgorde blijft staan.",
        }

    gekozen = sequentieel if afstand_sequentieel <= afstand_gegeven else naief
    besparing = afstand_gegeven - afstand_sequentieel
    return {
        "nummer": 31,
        "volgorde": [s["naam"] for s in gekozen],
        "zoekafstand_gegeven": afstand_gegeven,
        "zoekafstand_sequentieel": afstand_sequentieel,
        "besparing": besparing,
        "sequentieel": gekozen is sequentieel,
        "tekst": (f"Sequentieel lezen bespaart {besparing} bytes leeskopbeweging "
                  f"({afstand_sequentieel} tegen {afstand_gegeven})."
                  if besparing > 0 else "De aangeleverde volgorde is al zo rustig "
                  "mogelijk; sequentieel lezen wint niets."),
    }


def meet_blokgrootte(pad: str | Path, *,
                     blokgroottes: tuple[int, ...] = (64 * 1024, 1024 * 1024, 4 * 1024 * 1024)
                     ) -> dict:
    """31 — Meet met echte blokgroottes hoe snel een bestand sequentieel leest.

    Voor elke blokgrootte wordt het bestand volledig ingelezen en de doorvoer gemeten.
    Zo is te zien welke blokgrootte het sequentiële lezen van deze kaart het beste
    ligt; de snelste wordt aanbevolen.
    """
    pad = Path(pad)
    if not pad.is_file():
        raise FileNotFoundError(f"{pad} is geen bestand")
    metingen: list[dict] = []
    for grootte in blokgroottes:
        grootte = max(1024, int(grootte))
        start = time.monotonic()
        gelezen = 0
        with pad.open("rb") as stream:
            while stuk := stream.read(grootte):
                gelezen += len(stuk)
        seconden = max(time.monotonic() - start, 1e-6)
        metingen.append({"blokgrootte": grootte, "seconden": round(seconden, 4),
                         "mbps": round(gelezen / 1024 / 1024 / seconden, 1)})
    beste = max(metingen, key=lambda m: m["mbps"])
    return {
        "nummer": 31,
        "bestand": pad.name,
        "bytes": pad.stat().st_size,
        "metingen": metingen,
        "beste_blokgrootte": beste["blokgrootte"],
        "tekst": (f"Snelste blokgrootte voor {pad.name}: {beste['blokgrootte']} bytes "
                  f"({beste['mbps']} MB/s)."),
    }


# --------------------------------------------------------------------------
# De tabel en de beschrijving
# --------------------------------------------------------------------------

#: De vier opties van groep B die deze module zelf invult, met per rij het nummer,
#: de titel en de functie die het echte werk doet.
OPTIES: tuple[dict, ...] = (
    {"nummer": 22, "titel": "Netwerkopslag als eerste kopie", "functienaam": "netwerk_eerste_kopie"},
    {"nummer": 26, "titel": "Procesprioriteit", "functienaam": "procesprioriteit"},
    {"nummer": 30, "titel": "Overnemen op een tweede machine", "functienaam": "overnemen"},
    {"nummer": 31, "titel": "Leespatroon optimaliseren", "functienaam": "leespatroon"},
)

#: De overige opties van groep B; die zijn eerder gebouwd en leven in een andere
#: module. Ze worden hier alleen genoemd zodat de groep compleet in beeld is.
AL_GEBOUWD: tuple[tuple[int, str, str], ...] = (
    (20, "Parallelle stromen", "werdens_media_ingest.ingest_card (streams)"),
    (21, "Buffergrootte instellen", "werdens_media_ingest._vertraagd_lezen (buffer_bytes)"),
    (23, "Snelheidsmeting per schijf", "werdens_media_ingest.ingest_card (throughput_per_destination)"),
    (24, "Temperatuurbewaking", "drive_health.Temperatuurbewaking"),
    (25, "Pauzeren en doorgaan", "werdens_media_ingest.ingest_card (pause_event)"),
    (27, "Bestandsvolgorde per grootte", "werdens_media_ingest.sorteer_bestanden"),
    (28, "Vooraf inventariseren", "werdens_media_ingest.selectie"),
    (29, "Tussenstand bewaren", "werdens_media_ingest._schrijf_journal"),
    (32, "Schrijfcache uitzetten", "werdens_media_ingest._vertraagd_lezen (direct_schrijven)"),
    (33, "Trage kaart melden", "werdens_media_ingest.SLOW_CARD_MBPS"),
    (34, "Doorvoerplafond", "werdens_media_ingest.ingest_card (max_megabytes_per_second)"),
    (35, "Bestandsteller", "werdens_media_ingest.ingest_card (progress)"),
    (36, "Herstel zonder dataverlies", "werdens_media_ingest._vind_tussenstand"),
)


def tabel() -> list[dict]:
    """De opties van groep B op een rij: nieuw én al gebouwd."""
    regels = [{"nummer": rij["nummer"], "titel": rij["titel"], "functienaam": rij["functienaam"],
               "nieuw": True} for rij in OPTIES]
    regels += [{"nummer": nummer, "titel": titel, "functienaam": waar, "nieuw": False}
               for nummer, titel, waar in AL_GEBOUWD]
    regels.sort(key=lambda r: r["nummer"])
    return regels


def beschrijf() -> str:
    """Een leesbare tabel van groep B voor op de opdrachtregel."""
    regels = ["Ingest-prestaties en schrijven (250-boek 20-36)", "",
              f"Reserveruimte die vrij blijft op een bestemming: {RESERVE_BYTES} bytes", "",
              "Nog te bouwen in deze module:"]
    for rij in OPTIES:
        regels.append(f"{rij['nummer']:>3}  {rij['titel']:<32} {rij['functienaam']}")
    regels += ["", "Al gebouwd in een andere module:"]
    for nummer, titel, waar in AL_GEBOUWD:
        regels.append(f"{nummer:>3}  {titel:<32} {waar}")
    return "\n".join(regels)
