"""Kiosk, behuizing en stroom: groep L van het 250-boek (opties 188-203).

Deze module gaat over de kast om de innamemachine heen. Hoe gedraagt de software
zich als er geen muis en toetsenbord bij staan (188, 189, 197, 201), hoe laat de
machine zien wat hij doet zonder dat iemand naar het scherm kijkt (190, 191, 199,
202), en hoe zit het met stroom en warmte binnen de behuizing (192, 193, 194,
203). Daar hoort ook bij: de behuizing zelf vastleggen (195), een losgeraakte
kabel opmerken (196), een onderhoudsmodus met een beheerderscode (198) en een
kalibratietest voor het aanraakscherm (200).

Wat in `hardware.py` al als onderdeel beschreven stond — statuslamp 286,
temperatuursensor 288, noodaccu 287, kastslot 297 — wordt hier niet overgedaan.
Dit zijn de berekeningen en plannen erachter: de luchtstroom uitrekenen, de
overbrugtijd op het echte verbruik zetten, de vergrendeling plannen.

Er wordt nooit echte hardware aangeraakt. De proefstukken (het geluidssignaal,
het behuizingsplan, de opstartdienst) worden alleen geschreven in de map die de
aanroeper zelf opgeeft; nooit ergens anders.
"""
from __future__ import annotations

import json
import math
import struct
import wave
from datetime import datetime, timedelta
from pathlib import Path

# --------------------------------------------------------------------------
# 188-189: kiosk en bediening op afstand
# --------------------------------------------------------------------------

#: Manieren waarop een onderhoudsmonteur tóch binnen kan komen in kioskmodus.
ONTSNAPPING = ("beheerderscode", "onderhoudsmodus", "stroomtoets")


def kioskmodus(*, volledig_scherm: bool = True, afsluitknop: bool = False,
               ontsnappingsroute: str = "beheerderscode", uitweg_code: str = "") -> dict:
    """188 — Volledig scherm zonder afsluitknop, maar mét een uitweg.

    Een kiosk zonder enige uitweg is ononderhoudbaar: als de software vastloopt
    staat de machine stil. Deze functie zegt eerlijk of de opzet klopt. Zonder
    geldige ontsnappingsroute blijft ``zonder_uitgang`` wel waar, maar komt er
    een waarschuwing bij.
    """
    route = str(ontsnappingsroute)
    route_geldig = route in ONTSNAPPING
    zonder_uitgang = not afsluitknop
    waarschuwingen: list[str] = []
    if not volledig_scherm:
        waarschuwingen.append("Zonder volledig scherm is het geen echte kioskmodus.")
    if zonder_uitgang and not route_geldig:
        waarschuwingen.append(
            "Geen afsluitknop én geen geldige ontsnappingsroute: de machine is "
            f"niet meer te onderhouden. Kies uit {', '.join(ONTSNAPPING)}.")
    if route == "beheerderscode" and not uitweg_code:
        waarschuwingen.append("De ontsnappingsroute is een beheerderscode, maar er is geen code ingesteld.")
    return {
        "volledig_scherm": volledig_scherm,
        "afsluitknop": afsluitknop,
        "ontsnappingsroute": route,
        "zonder_uitgang": zonder_uitgang,
        "route_geldig": route_geldig,
        "waarschuwingen": waarschuwingen,
        "tekst": ("Kioskmodus zonder uitgang, met " + (route if route_geldig else "geen uitweg")
                  if zonder_uitgang else "Er is een afsluitknop; dit is geen kioskmodus zonder uitgang."),
    }


def grote_knoppen(scherm_diagonaal_inch: float, breedte_px: int, hoogte_px: int, *,
                  knop_px: int, minimum_mm: float = 15.0) -> dict:
    """189 — Haalt een knop de maat die met werkhandschoenen nodig is?

    Uit de schermdiagonaal en de resolutie volgt het aantal millimeter per pixel.
    Een knop met handschoenen aan hoort minstens ``minimum_mm`` groot te zijn
    (15 mm is de gangbare norm). De aanbevolen knopgrootte in pixels volgt uit
    diezelfde verhouding.
    """
    diagonaal_px = math.hypot(breedte_px, hoogte_px)
    ppi = diagonaal_px / scherm_diagonaal_inch if scherm_diagonaal_inch > 0 else 0.0
    mm_per_px = 25.4 / ppi if ppi > 0 else 0.0
    knop_mm = knop_px * mm_per_px
    aanbevolen_px = math.ceil(minimum_mm / mm_per_px) if mm_per_px > 0 else None
    voldoende = knop_mm >= minimum_mm
    return {
        "ppi": round(ppi, 1),
        "mm_per_px": round(mm_per_px, 4),
        "knop_mm": round(knop_mm, 1),
        "minimum_mm": minimum_mm,
        "voldoende": voldoende,
        "aanbevolen_knop_px": aanbevolen_px,
        "tekst": (f"De knop is {knop_mm:.1f} mm — groot genoeg voor handschoenen."
                  if voldoende else
                  f"De knop is {knop_mm:.1f} mm, te klein; maak hem minstens "
                  f"{aanbevolen_px} px ({minimum_mm:.0f} mm)."),
    }


# --------------------------------------------------------------------------
# 190-191: laten zien en horen wat er gebeurt
# --------------------------------------------------------------------------

#: Welke kleur hoort bij welke toestand, en hoe belangrijk de toestand is.
STATUSKLEUR = {
    "fout": {"kleur": "rood", "rang": 3},
    "bezig": {"kleur": "blauw", "rang": 2},
    "klaar": {"kleur": "groen", "rang": 1},
    "wacht": {"kleur": "geel", "rang": 0},
    "uit": {"kleur": "uit", "rang": -1},
}


def statuslampje(toestanden: list[str]) -> dict:
    """190 — Welke kleur moet het lampje op de behuizing zijn?

    Er kunnen meerdere innames tegelijk lopen. De belangrijkste toestand wint:
    een fout gaat vóór bezig, bezig vóór klaar, klaar vóór wacht. Zo hoeft
    niemand naar het scherm te kijken om te zien dat er iets mis is.
    """
    bekend = [t for t in toestanden if t in STATUSKLEUR]
    onbekend = sorted({t for t in toestanden if t not in STATUSKLEUR})
    if not bekend:
        zwaarste = "uit"
    else:
        zwaarste = max(bekend, key=lambda t: STATUSKLEUR[t]["rang"])
    kleur = STATUSKLEUR[zwaarste]["kleur"]
    return {
        "toestanden": list(toestanden),
        "onbekend": onbekend,
        "kleur": kleur,
        "zwaarste": zwaarste,
        "tekst": f"Het lampje staat op {kleur} ({zwaarste}).",
    }


def geluidssignaal(map_: str | Path, *, frequentie_hz: float = 880.0, duur_ms: int = 300,
                   volume: float = 0.5, naam: str = "klaar.wav",
                   samplerate: int = 44100) -> dict:
    """191 — Schrijf een piep weg als WAV-bestand zodra de ingest klaar is.

    Er wordt alleen in de opgegeven map geschreven. De toonhoogte, lengte en het
    volume zijn instelbaar; het volume wordt netjes tussen 0 en 1 geknepen zodat
    het bestand niet vervormt.
    """
    map_ = Path(map_)
    if not map_.is_dir():
        raise NotADirectoryError(f"{map_} bestaat niet; er wordt nergens anders geschreven")
    if duur_ms <= 0:
        raise ValueError("De duur moet groter dan nul zijn")
    amplitude = int(32767 * min(max(volume, 0.0), 1.0))
    frames = int(samplerate * duur_ms / 1000)
    pad = map_ / naam
    with wave.open(str(pad), "wb") as wav:
        wav.setnchannels(1)
        wav.setsampwidth(2)
        wav.setframerate(samplerate)
        blok = b"".join(
            struct.pack("<h", int(amplitude * math.sin(2 * math.pi * frequentie_hz * i / samplerate)))
            for i in range(frames))
        wav.writeframes(blok)
    return {"pad": str(pad), "frames": frames, "duur_ms": duur_ms,
            "frequentie_hz": frequentie_hz, "samplerate": samplerate,
            "bytes": pad.stat().st_size,
            "tekst": f"Een piep van {duur_ms} ms ({frequentie_hz:.0f} Hz) staat in {pad.name}."}


# --------------------------------------------------------------------------
# 192-194: stroom en warmte
# --------------------------------------------------------------------------

def voedingscontrole(accu_wh: float, verbruik_w: float, *, drempel_minuten: float = 10.0,
                     rendement: float = 0.9, netspanning: bool = True) -> dict:
    """192 — Waarschuw bij stroomuitval of een noodaccu die bijna leeg is.

    De overbrugtijd wordt op het werkelijke verbruik gerekend, niet op het
    opgegeven vermogen van de accu: niet elke wattuur komt er ook echt uit
    (``rendement``). Zakt de resterende tijd onder ``drempel_minuten``, dan is
    het tijd om de ingest netjes af te ronden.
    """
    if verbruik_w <= 0:
        raise ValueError("Het verbruik moet groter dan nul zijn")
    restminuten = accu_wh * rendement / verbruik_w * 60
    te_laag = restminuten < drempel_minuten
    return {
        "accu_wh": accu_wh,
        "verbruik_w": verbruik_w,
        "restminuten": round(restminuten, 1),
        "drempel_minuten": drempel_minuten,
        "netspanning": netspanning,
        "waarschuwing": te_laag,
        "tekst": (f"Stroomuitval: de noodaccu houdt het nog {restminuten:.0f} minuten vol — "
                  "rond de ingest nu af." if te_laag else
                  f"Bij stroomuitval is er nog {restminuten:.0f} minuten overbrugtijd."),
    }


def nette_afsluiting(restminuten: float, open_bestand_mb: float, doorvoer_mbps: float, *,
                     marge_minuten: float = 2.0) -> dict:
    """193 — Stop veilig in plaats van abrupt: kan dit bestand nog af?

    Als de resterende tijd op de accu groot genoeg is om het openstaande bestand
    af te maken plus een marge, wordt er rustig doorgewerkt. Zo niet, dan stopt
    de ingest nu en wordt het halve bestand opnieuw gedaan zodra de stroom terug
    is.
    """
    if doorvoer_mbps <= 0:
        raise ValueError("De doorvoer moet groter dan nul zijn")
    schrijftijd = open_bestand_mb / doorvoer_mbps
    kan_afmaken = schrijftijd + marge_minuten <= restminuten
    return {
        "restminuten": restminuten,
        "bestand_minuten": round(schrijftijd, 1),
        "marge_minuten": marge_minuten,
        "kan_afmaken": kan_afmaken,
        "plan": ("het openstaande bestand afmaken en daarna stoppen"
                 if kan_afmaken else
                 "nu stoppen; het openstaande bestand wordt bij herstel opnieuw gedaan"),
        "tekst": (f"Er is tijd om het bestand af te maken ({schrijftijd:.1f} min)."
                  if kan_afmaken else
                  f"Te krap: het bestand vraagt {schrijftijd:.1f} min, er is {restminuten:.0f} min."),
    }


def temperatuur_behuizing(metingen: list[float], *, grens: float = 45.0,
                          vermogen_w: float | None = None, delta_t_k: float = 10.0) -> dict:
    """194 — Warmte binnen de kast bewaken, en de luchtstroom erachter uitrekenen.

    ``metingen`` zijn de temperaturen van de sensoren (bij voorkeur op de
    schijven, niet in de kast). Wordt ``vermogen_w`` meegegeven, dan rekent de
    functie ook uit hoeveel lucht er per uur door de kast moet om dat vermogen
    bij ``delta_t_k`` opwarming kwijt te raken. Dat is echte warmteleer:
    luchtstroom = vermogen / (luchtdichtheid × warmtecapaciteit × opwarming).
    """
    if not metingen:
        return {"max": None, "te_warm": None, "aantal": 0,
                "tekst": "Geen metingen; de warmte in de kast is niet te beoordelen."}
    hoogste = max(metingen)
    te_warm = hoogste >= grens
    uit = {
        "max": round(hoogste, 1),
        "grens": grens,
        "aantal": len(metingen),
        "te_warm": te_warm,
    }
    if vermogen_w is not None and delta_t_k > 0:
        # rho = 1.2 kg/m3, cp = 1005 J/(kg·K) — de gangbare waarden voor lucht.
        m3_per_s = vermogen_w / (1.2 * 1005 * delta_t_k)
        uit["luchtstroom_m3_per_uur"] = round(m3_per_s * 3600, 1)
        uit["delta_t_k"] = delta_t_k
    uit["tekst"] = (f"{hoogste:.0f} °C — te warm, koeling nakijken."
                    if te_warm else f"{hoogste:.0f} °C — binnen de grens van {grens:.0f} °C.")
    return uit


# --------------------------------------------------------------------------
# 195-196: de behuizing en wat eraan hangt
# --------------------------------------------------------------------------

def behuizing(map_: str | Path, *, hoogte_mm: int, breedte_mm: int, diepte_mm: int,
              materiaal: str = "staal", slot: bool = True, naam: str = "behuizing.json",
              sleutelhouders: int = 2, service_interval_dagen: int = 365) -> dict:
    """195 — Leg de behuizing en de vergrendeling vast als bestand.

    Het plan wordt als JSON weggeschreven in de opgegeven map, zodat de kast in
    het magazijn en op locatie dezelfde beschrijving hebben. De diepte moet een
    kaartlezer met kaart kunnen huisvesten (minstens 300 mm); daar hoort een
    waarschuwing bij in plaats van een stille goedkeuring.
    """
    map_ = Path(map_)
    if not map_.is_dir():
        raise NotADirectoryError(f"{map_} bestaat niet; er wordt nergens anders geschreven")
    waarschuwingen: list[str] = []
    if diepte_mm < 300:
        waarschuwingen.append("Minder dan 300 mm diep: een kaartlezer met kaart erin past niet.")
    if slot and sleutelhouders < 1:
        waarschuwingen.append("Een kast met slot zonder sleutelhouder is niet te openen.")
    plan = {
        "afmetingen_mm": {"hoogte": hoogte_mm, "breedte": breedte_mm, "diepte": diepte_mm},
        "materiaal": materiaal,
        "vergrendeling": {
            "slot": slot,
            "sleutelhouders": sleutelhouders if slot else 0,
            "service_interval_dagen": service_interval_dagen,
            "let_op": "Het slot houdt de SSD's binnen, maar moet de kaart er juist in en uit laten.",
        },
        "waarschuwingen": waarschuwingen,
    }
    pad = map_ / naam
    pad.write_text(json.dumps(plan, indent=2, ensure_ascii=False), encoding="utf-8")
    return {"pad": str(pad), "plan": plan, "waarschuwingen": waarschuwingen,
            "tekst": (f"Behuizingsplan weggeschreven: {hoogte_mm}×{breedte_mm}×{diepte_mm} mm, "
                      f"{materiaal}, " + ("met slot." if slot else "zonder slot."))}


def kabelcontrole(verwacht: list[str], gevonden: list[str]) -> dict:
    """196 — Meld dat een schijf of lezer is losgeraakt.

    Wat verwacht werd maar niet gevonden is, is losgeraakt; wat gevonden werd
    maar niet verwacht, is nieuw aangesloten. Dat laatste is geen fout, maar wel
    iets om te weten voordat de ingest begint.
    """
    verwacht_set = set(verwacht)
    gevonden_set = set(gevonden)
    losgeraakt = sorted(verwacht_set - gevonden_set)
    nieuw = sorted(gevonden_set - verwacht_set)
    return {
        "losgeraakt": losgeraakt,
        "nieuw": nieuw,
        "compleet": not losgeraakt,
        "tekst": ("Alle kabels en apparaten zijn er." if not losgeraakt else
                  "Losgeraakt of niet gevonden: " + ", ".join(losgeraakt) + "."),
    }


# --------------------------------------------------------------------------
# 197-198: opstarten en beheer
# --------------------------------------------------------------------------

def autostart(map_: str | Path, *, programma: str, gebruiker: str = "kiosk",
              naam: str = "innamesoftware", service_naam: str = "") -> dict:
    """197 — Laat de machine meteen in de innamesoftware starten.

    Er wordt een systemd-gebruikersdienst geschreven in de opgegeven map, die de
    machine na het inloggen direct in de app laat opstarten en bij een crash
    opnieuw probeert. Zonder programma weigert de functie: een lege ExecStart
    zou de machine onbruikbaar maken.
    """
    if not programma:
        raise ValueError("Zonder programma is er niets om mee op te starten")
    map_ = Path(map_)
    if not map_.is_dir():
        raise NotADirectoryError(f"{map_} bestaat niet; er wordt nergens anders geschreven")
    dienst = f"{naam}.service" if not service_naam else service_naam
    inhoud = (
        "[Unit]\n"
        f"Description=Innamesoftware ({naam})\n"
        "After=graphical.target\n\n"
        "[Service]\n"
        "Type=simple\n"
        f"User={gebruiker}\n"
        f"ExecStart={programma}\n"
        "Restart=on-failure\n"
        "RestartSec=5\n\n"
        "[Install]\n"
        "WantedBy=graphical.target\n"
    )
    pad = map_ / dienst
    pad.write_text(inhoud, encoding="utf-8")
    return {"pad": str(pad), "dienst": dienst, "programma": programma,
            "gebruiker": gebruiker, "inhoud": inhoud,
            "tekst": f"Opstartdienst {dienst} geschreven; {programma} start na inloggen."}


def onderhoudsmodus(code: str, *, juiste_code: str, duur_minuten: int = 30,
                    nu: datetime | None = None) -> dict:
    """198 — Sta tijdelijk beheer toe met een beheerderscode.

    Alleen met de juiste code gaat de onderhoudsmodus open, en hij sluit zichzelf
    na ``duur_minuten`` weer. Zo blijft de kiosk dicht en is er toch een weg naar
    binnen voor de monteur.
    """
    nu = nu or datetime.now()
    toegestaan = bool(juiste_code) and code == juiste_code
    verloopt = (nu + timedelta(minutes=duur_minuten)) if toegestaan else None
    return {
        "toegestaan": toegestaan,
        "verloopt": verloopt.isoformat(timespec="seconds") if verloopt else None,
        "duur_minuten": duur_minuten,
        "tekst": (f"Onderhoudsmodus open tot {verloopt.isoformat(timespec='minutes')}."
                  if toegestaan else "Verkeerde code; de onderhoudsmodus blijft dicht."),
    }


# --------------------------------------------------------------------------
# 199-202: het scherm
# --------------------------------------------------------------------------

def staand_scherm(breedte_px: int, hoogte_px: int, *,
                  elementen: list[tuple[str, int]] | None = None) -> dict:
    """199 — Reken de indeling door voor een verticaal scherm.

    Op zijn kant wordt het scherm smal en hoog. Vaste elementen (kop, statusbalk)
    worden van boven naar beneden gestapeld; wat overblijft is ruimte voor de
    kaartenlijst. Past het niet, dan wordt dat gezegd in plaats van dat de lijst
    van het scherm valt.
    """
    elementen = elementen or []
    verticale_breedte = min(breedte_px, hoogte_px)
    verticale_hoogte = max(breedte_px, hoogte_px)
    vast = sum(h for _, h in elementen)
    ruimte_over = verticale_hoogte - vast
    past = ruimte_over > 0
    return {
        "verticale_breedte": verticale_breedte,
        "verticale_hoogte": verticale_hoogte,
        "elementen": [{"naam": n, "hoogte_px": h} for n, h in elementen],
        "vast_px": vast,
        "ruimte_over_px": ruimte_over,
        "past": past,
        "tekst": (f"Staand scherm {verticale_breedte}×{verticale_hoogte} px; "
                  f"{ruimte_over} px over voor de kaartenlijst." if past else
                  f"De vaste elementen ({vast} px) passen niet op {verticale_hoogte} px hoog."),
    }


def aanraakkalibratie(metingen: list[dict], *, tolerantie_px: float = 10.0) -> dict:
    """200 — Test het aanraakscherm en reken de afwijking uit.

    Elke meting heeft een ``verwacht`` en een ``gemeten`` punt. De functie geeft
    de grootste afwijking, of die binnen de tolerantie valt, en de gemiddelde
    verschuiving waarmee het scherm bijgesteld kan worden. Zo weet je of de
    kalibratie klopt voordat de set begint.
    """
    if not metingen:
        return {"aantal": 0, "max_afwijking_px": None, "goed": None,
                "tekst": "Geen metingen om te beoordelen."}
    afwijkingen = []
    dx_totaal = dy_totaal = 0.0
    for m in metingen:
        vx, vy = m["verwacht"]
        gx, gy = m["gemeten"]
        dx_totaal += gx - vx
        dy_totaal += gy - vy
        afwijkingen.append(math.hypot(gx - vx, gy - vy))
    max_afwijking = max(afwijkingen)
    n = len(metingen)
    return {
        "aantal": n,
        "max_afwijking_px": round(max_afwijking, 1),
        "tolerantie_px": tolerantie_px,
        "goed": max_afwijking <= tolerantie_px,
        "verschuiving": {"dx": round(dx_totaal / n, 1), "dy": round(dy_totaal / n, 1)},
        "tekst": (f"Grootste afwijking {max_afwijking:.1f} px — binnen de tolerantie."
                  if max_afwijking <= tolerantie_px else
                  f"Grootste afwijking {max_afwijking:.1f} px, te veel; kalibreren opnieuw."),
    }


def zonder_toetsenbord(acties: dict[str, bool]) -> dict:
    """201 — Is alles met alleen aanraking te bedienen?

    ``acties`` koppelt elke handeling aan de vraag of er een aanraakroute voor
    is. Elke handeling zonder aanraakroute is op een kiosk onbereikbaar en wordt
    opgesomd; de rest van de machine mag geen toetsenbord nodig hebben.
    """
    ontbreekt = sorted(naam for naam, via_aanraking in acties.items() if not via_aanraking)
    return {
        "aantal": len(acties),
        "ontbreekt": ontbreekt,
        "volledig": not ontbreekt,
        "tekst": ("Alles is met aanraking te bedienen." if not ontbreekt else
                  "Alleen met toetsenbord te bereiken: " + ", ".join(ontbreekt) + "."),
    }


def nachtmodus(helderheid_pct: int, *, uur: int | None = None, licht_lux: float | None = None,
               drempel_lux: float = 30.0, nacht_pct: int = 20) -> dict:
    """202 — Minder fel scherm in een donkere ruimte.

    Is het nacht (op de klok) of meet de lichtsensor minder dan ``drempel_lux``,
    dan gaat het scherm terug naar ``nacht_pct``. De ingestelde helderheid wordt
    netjes tussen 0 en 100 geknepen, zodat er nooit een onbruikbaar scherm
    overblijft.
    """
    nacht = False
    if uur is not None and (uur >= 20 or uur < 7):
        nacht = True
    if licht_lux is not None and licht_lux < drempel_lux:
        nacht = True
    doel = nacht_pct if nacht else helderheid_pct
    doel = min(max(doel, 1), 100)
    return {
        "nacht": nacht,
        "doel_pct": doel,
        "ingesteld_pct": helderheid_pct,
        "tekst": (f"Nachtmodus: het scherm gaat naar {doel}%." if nacht
                  else f"Gewone helderheid: {doel}%."),
    }


def stroomverbruik(verbruikers: list[dict], *, uren_per_dag: float = 8.0,
                   tarief_per_kwh: float = 0.35, dagen_per_jaar: int = 250) -> dict:
    """203 — Houd het verbruik van de innamemachine bij.

    ``verbruikers`` zijn onderdelen met een ``naam`` en een ``watt``. Uit het
    aantal draaiuren per dag volgt het verbruik in kWh, de kosten per dag en per
    jaar. Zo is te zien of een zwaardere machine de moeite waard is.
    """
    per_onderdeel = []
    totaal_watt = 0.0
    for onderdeel in verbruikers:
        watt = float(onderdeel.get("watt", 0))
        totaal_watt += watt
        per_onderdeel.append({"naam": onderdeel.get("naam", "?"), "watt": watt,
                              "kwh_per_dag": round(watt * uren_per_dag / 1000, 3)})
    kwh_per_dag = totaal_watt * uren_per_dag / 1000
    return {
        "totaal_watt": round(totaal_watt, 1),
        "uren_per_dag": uren_per_dag,
        "kwh_per_dag": round(kwh_per_dag, 3),
        "kosten_per_dag": round(kwh_per_dag * tarief_per_kwh, 3),
        "kosten_per_jaar": round(kwh_per_dag * tarief_per_kwh * dagen_per_jaar, 2),
        "per_onderdeel": per_onderdeel,
        "tekst": (f"{totaal_watt:.0f} W, {kwh_per_dag:.2f} kWh per dag — "
                  f"€{kwh_per_dag * tarief_per_kwh:.2f} per dag."),
    }


# --------------------------------------------------------------------------
# De tabel
# --------------------------------------------------------------------------

#: De zestien opties van groep L met de functie die het echte werk doet.
OPTIES = (
    (188, "Kioskmodus zonder uitgang", "kioskmodus"),
    (189, "Grote aanraakknoppen", "grote_knoppen"),
    (190, "Statuslampje op de behuizing", "statuslampje"),
    (191, "Geluidssignaal bij klaar", "geluidssignaal"),
    (192, "Voedingscontrole", "voedingscontrole"),
    (193, "Nette afsluiting bij stroomuitval", "nette_afsluiting"),
    (194, "Temperatuur in de behuizing", "temperatuur_behuizing"),
    (195, "Behuizing met slot", "behuizing"),
    (196, "Kabelcontrole", "kabelcontrole"),
    (197, "Direct opstarten in de app", "autostart"),
    (198, "Onderhoudsmodus", "onderhoudsmodus"),
    (199, "Staand scherm", "staand_scherm"),
    (200, "Aanraakkalibratie", "aanraakkalibratie"),
    (201, "Zonder toetsenbord", "zonder_toetsenbord"),
    (202, "Nachtmodus", "nachtmodus"),
    (203, "Stroomverbruik meten", "stroomverbruik"),
)


def beschrijf() -> str:
    """Een leesbare tabel van de groep: nummer, optie en functie."""
    regels = ["Kiosk, behuizing en stroom (250-boek 188-203)", "",
              f"{'nr':>3}  {'optie':<34} functie", "-" * 70]
    for nummer, titel, functie in OPTIES:
        regels.append(f"{nummer:>3}  {titel:<34} {functie}")
    return "\n".join(regels)
