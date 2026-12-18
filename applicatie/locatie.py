"""Locatie van de flightcase: waar staat de koffer en hoe ver is die van de studio.

De koffer (een pc in een flightcase) meldt zijn stand aan het meldpunt in de studio. Die stand moet
ook zeggen *waar* de koffer staat, zodat de studio in één oogopslag ziet waar elke koffer is en hoe
ver die van de studio vandaan staat. Deze module bouwt zo'n locatie op, bewaakt hem, zet hem om naar
leesbare tekst en rekent de afstand en de kompasrichting tot een ander punt uit.

Twee keuzes lopen als een rode draad door de module en staan daarom in de vorm van de gegevens:

* **Alleen wat er echt is.** Een leeg veld komt niet als lege tekst of ``None`` in de locatie te
  staan. Zo blijft "niets gemeld" te onderscheiden van "leeg gemeld" en leest een leeg veld nooit
  als een geldige plek.
* **Coördinaten zijn een paar.** Een breedtegraad zonder lengtegraad zegt niets: daarom weigert
  :func:`maak_locatie` een locatie met maar één van de twee, en zegt :func:`heeft_coordinaten`
  eerlijk "nee" als ze er niet allebei zijn.

Alles is Nederlandstalig en gebruikt alleen de standaardbibliotheek.
"""
from __future__ import annotations

import math

#: De aardstraal in kilometers waarover we rekenen (gemiddelde waarde volgens de IUGG). Eén vaste
#: waarde, zodat dezelfde twee punten altijd dezelfde afstand opleveren.
AARDSTRAAL_KM = 6371.0088

#: Zoveel decimalen tonen we bij coördinaten. Vier decimalen is ongeveer tien meter nauwkeurig en
#: daarmee ruim genoeg om een gebouw aan te wijzen.
DECIMALEN = 4

#: De vorm van een lege locatie: geen naam, geen adres, geen coördinaten. Handig als beginpunt in
#: plaats van een zelfgemaakte dict, want zo ziet "niets gemeld" er overal hetzelfde uit.
LEEG = {"naam": "", "adres": "", "lat": None, "lon": None}

#: De zestien kompasrichtingen met de klok mee vanaf het noorden. De namen zijn de Nederlandse
#: windstreken; de volgorde hoort bij het aantal graden (noord = 0, oost = 90, enzovoort).
RICHTINGEN = (
    "noord", "noordnoordoost", "noordoost", "oostnoordoost",
    "oost", "oostzuidoost", "zuidoost", "zuidzuidoost",
    "zuid", "zuidzuidwest", "zuidwest", "westzuidwest",
    "west", "westnoordwest", "noordwest", "noordnoordwest",
)

__all__ = [
    "AARDSTRAAL_KM", "DECIMALEN", "LEEG", "RICHTINGEN", "afstand_km", "afstand_tekst",
    "beschrijf", "heeft_coordinaten", "kaart_url", "kompasrichting", "locatie_regel",
    "locatie_tekst", "maak_locatie",
]


def _getal(waarde, veld: str) -> float | None:
    """Lees één coördinaat als getal; ``None`` betekent "niet ingevuld".

    WAT: een getal of een tekst die als getal te lezen is wordt een ``float``; ``None`` en een lege
    tekst betekenen "niet ingevuld" en leveren ``None``.
    HOE: we accepteren ook tekst, want een locatie komt vaak als tekst uit een JSON-bericht of een
    formulier binnen. Lukt het lezen niet, dan zeggen we dat met de veldnaam erbij, in plaats van
    zelf een getal te gokken.
    """
    if waarde is None:
        return None
    if isinstance(waarde, str) and not waarde.strip():
        return None
    try:
        return float(waarde)
    except (TypeError, ValueError):
        raise ValueError(f"{veld} is geen getal: {waarde!r}") from None


def _tekst(locatie, veld: str) -> str:
    """Haal een tekstveld veilig uit een locatie; ontbrekend of leeg wordt een lege tekst."""
    if not locatie:
        return ""
    waarde = locatie.get(veld)
    if waarde is None:
        return ""
    return str(waarde).strip()


def _coordinaat_tekst(locatie) -> str:
    """De coördinaten als ``"52.0907, 5.1214"`` (vier decimalen), of leeg als ze er niet zijn."""
    if not heeft_coordinaten(locatie):
        return ""
    lat = float(locatie["lat"])
    lon = float(locatie["lon"])
    return f"{lat:.{DECIMALEN}f}, {lon:.{DECIMALEN}f}"


def maak_locatie(*, naam: str = "", adres: str = "", lat=None, lon=None) -> dict:
    """Maak één locatie van losse velden.

    WAT: zet naam, adres en coördinaten om in één locatie-dict; alleen de gevulde velden komen erin
    te staan, zodat een lege locatie ``{}`` is en niet een dict vol lege strings.
    HOE: tekstvelden worden getrimd; lege tekstvelden en ontbrekende coördinaten worden weggelaten.
    Breedte- en lengtegraad horen bij elkaar (één van de twee is zinloos) en de grenzen van de aarde
    (``-90..90`` en ``-180..180``) worden bewaakt; alles wat niet klopt geeft een ``ValueError`` met
    de reden erbij, in plaats van stil een onmogelijke locatie.
    """
    uitkomst: dict = {}
    schone_naam = str(naam).strip()
    schoon_adres = str(adres).strip()
    if schone_naam:
        uitkomst["naam"] = schone_naam
    if schoon_adres:
        uitkomst["adres"] = schoon_adres

    breedte = _getal(lat, "lat")
    lengte = _getal(lon, "lon")
    if (breedte is None) != (lengte is None):
        raise ValueError("lat en lon horen bij elkaar: vul ze allebei in of laat ze allebei leeg")
    if breedte is not None and lengte is not None:
        if not -90.0 <= breedte <= 90.0:
            raise ValueError(f"lat moet tussen -90 en 90 liggen, niet {breedte}")
        if not -180.0 <= lengte <= 180.0:
            raise ValueError(f"lon moet tussen -180 en 180 liggen, niet {lengte}")
        uitkomst["lat"] = breedte
        uitkomst["lon"] = lengte
    return uitkomst


def heeft_coordinaten(locatie) -> bool:
    """Zeg of deze locatie een bruikbaar paar coördinaten heeft.

    WAT: ``True`` als zowel de breedte- als de lengtegraad er is, anders ``False``.
    HOE: ``None``, een lege tekst of een ontbrekend veld telt allemaal als "niet ingevuld"; een nul
    (de evenaar of de nulmeridiaan) is een echt coördinaat en telt dus wél mee. Eén van de twee is
    niet genoeg, want daar valt geen punt mee aan te wijzen.
    """
    if not locatie:
        return False
    breedte = locatie.get("lat")
    lengte = locatie.get("lon")
    if breedte is None or lengte is None:
        return False
    if isinstance(breedte, str) and not breedte.strip():
        return False
    if isinstance(lengte, str) and not lengte.strip():
        return False
    return True


def locatie_tekst(locatie) -> str:
    """De leesbare plek zonder coördinaten.

    WAT: ``"Set 2, Studio Hilversum"`` (naam en adres met een komma), of alleen de naam, of alleen
    het adres, of ``"52.0907, 5.1214"`` als er alleen coördinaten zijn, of ``""`` als er niets is.
    HOE: naam en adres worden met een komma aan elkaar geplakt en apart getrimd. Zijn er geen
    tekstvelden maar wel coördinaten, dan tonen we de coördinaten, want dat is dan het enige dat de
    plek beschrijft.
    """
    naam = _tekst(locatie, "naam")
    adres = _tekst(locatie, "adres")
    if naam and adres:
        return f"{naam}, {adres}"
    if naam:
        return naam
    if adres:
        return adres
    return _coordinaat_tekst(locatie)


def locatie_regel(locatie) -> str:
    """De volledige regel van een locatie, met coördinaten erbij waar die er zijn.

    WAT: ``"Set 2, Studio Hilversum (52.0907, 5.1214)"``, of alleen de tekst, of alleen de
    coördinaten, of ``"locatie niet gemeld"`` als er niets is.
    HOE: we bouwen de regel uit twee losse delen — de tekst (naam/adres) en de coördinaten — zodat
    er nooit dubbel dezelfde coördinaten in de tekst staan. "locatie niet gemeld" is met opzet een
    hele zin: een leeg veld mag niet als een geldige plek lezen.
    """
    naam = _tekst(locatie, "naam")
    adres = _tekst(locatie, "adres")
    plaats = ", ".join(deel for deel in (naam, adres) if deel)
    coördinaten = _coordinaat_tekst(locatie)
    if plaats and coördinaten:
        return f"{plaats} ({coördinaten})"
    if plaats:
        return plaats
    if coördinaten:
        return coördinaten
    return "locatie niet gemeld"


def kaart_url(locatie) -> str:
    """De link naar een kaart (OpenStreetMap) voor deze locatie.

    WAT: ``https://www.openstreetmap.org/?mlat=<lat>&mlon=<lon>#map=15/<lat>/<lon>`` met vier
    decimalen, of ``""`` als er geen coördinaten zijn.
    HOE: één vaste vorm, zodat de studio de link kan openen zonder er iets bij te hoeven rekenen. De
    marker staat op dezelfde plek als de kaartuitsnede (zoom 15), zodat het punt meteen in het midden
    van de kaart valt.
    """
    if not heeft_coordinaten(locatie):
        return ""
    lat = float(locatie["lat"])
    lon = float(locatie["lon"])
    lat_tekst = f"{lat:.{DECIMALEN}f}"
    lon_tekst = f"{lon:.{DECIMALEN}f}"
    return (f"https://www.openstreetmap.org/?mlat={lat_tekst}&mlon={lon_tekst}"
            f"#map=15/{lat_tekst}/{lon_tekst}")


def afstand_km(van, naar) -> float | None:
    """De afstand in kilometers tussen twee locaties over het aardoppervlak.

    WAT: de afstand in kilometers (haversine), of ``None`` als een van beide geen coördinaten heeft.
    HOE: de haversine-formule over de vaste :data:`AARDSTRAAL_KM`. Ontbreekt bij één van de twee de
    coördinaten, dan verzinnen we geen afstand maar zeggen we ``None``; zo blijft "weet ik niet" te
    onderscheiden van "nul kilometer".
    """
    if not heeft_coordinaten(van) or not heeft_coordinaten(naar):
        return None
    lat1 = math.radians(float(van["lat"]))
    lon1 = math.radians(float(van["lon"]))
    lat2 = math.radians(float(naar["lat"]))
    lon2 = math.radians(float(naar["lon"]))
    dlat = lat2 - lat1
    dlon = lon2 - lon1
    a = math.sin(dlat / 2) ** 2 + math.cos(lat1) * math.cos(lat2) * math.sin(dlon / 2) ** 2
    return 2 * AARDSTRAAL_KM * math.asin(math.sqrt(a))


def kompasrichting(van, naar) -> str:
    """De kompasrichting van ``van`` naar ``naar`` als één van de zestien windstreken.

    WAT: bijvoorbeeld ``"noordwest"``, of ``""`` als een van beide geen coördinaten heeft.
    HOE: de koers (bearing) volgt uit de breedte- en lengtegraden; die koers in graden delen we door
    22,5 (het midden van elk van de zestien sectoren) en ronden we af op de dichtstbijzijnde sector.
    Met ``% 360`` komt 350 graden mooi bij noord uit in plaats van naast de lijst te vallen.
    """
    if not heeft_coordinaten(van) or not heeft_coordinaten(naar):
        return ""
    lat1 = math.radians(float(van["lat"]))
    lon1 = math.radians(float(van["lon"]))
    lat2 = math.radians(float(naar["lat"]))
    lon2 = math.radians(float(naar["lon"]))
    dlon = lon2 - lon1
    x = math.sin(dlon) * math.cos(lat2)
    y = math.cos(lat1) * math.sin(lat2) - math.sin(lat1) * math.cos(lat2) * math.cos(dlon)
    graden = (math.degrees(math.atan2(x, y)) + 360) % 360
    index = int(round(graden / 22.5)) % len(RICHTINGEN)
    return RICHTINGEN[index]


def afstand_tekst(km) -> str:
    """De afstand als nette, leesbare tekst.

    WAT: ``"ongeveer 850 m"`` onder één kilometer, anders ``"ongeveer 42 km"``; nul wordt
    ``"ongeveer 0 m"``. ``None`` (geen coördinaten) wordt ``"afstand niet vast te stellen"``.
    HOE: onder een kilometer tonen we meters, want dan is "ongeveer 850 m" duidelijker dan "ongeveer
    1 km". Ronde kilometers tonen we als hele kilometers. We kiezen de eenheid pas ná het afronden,
    zodat 0,9996 km netjes "ongeveer 1 km" wordt en niet "ongeveer 1000 m".
    """
    if km is None:
        return "afstand niet vast te stellen"
    kilometers = float(km)
    if kilometers < 1.0:
        meters = int(round(kilometers * 1000))
        if meters < 1000:
            return f"ongeveer {meters} m"
    return f"ongeveer {int(round(kilometers))} km"


def beschrijf(locatie, vanaf=None) -> str:
    """Beschrijf een locatie, en met ``vanaf`` erbij ook hoe ver en welke kant op.

    WAT: zonder ``vanaf`` gewoon de locatieregel. Met ``vanaf`` (ook een locatie) de locatieregel
    plus ``" — ongeveer 42 km noordwest"`` als beide coördinaten hebben; heeft een van beide geen
    coördinaten, dan komt er eerlijk ``" — afstand niet vast te stellen: coordinaten ontbreken"``
    achter.
    HOE: de afstand en de richting rekenen we van ``vanaf`` naar ``locatie`` (dus waar de koffer
    staat, gezien vanaf de studio). We laten het stuk over de afstand helemaal weg als we die niet
    kennen, maar zeggen het dan wél met zoveel woorden, zodat een ontbrekende afstand niet als
    "dichtbij" leest.
    """
    regel = locatie_regel(locatie)
    if vanaf is None:
        return regel
    if heeft_coordinaten(locatie) and heeft_coordinaten(vanaf):
        km = afstand_km(vanaf, locatie)
        richting = kompasrichting(vanaf, locatie)
        return f"{regel} — {afstand_tekst(km)} {richting}"
    return f"{regel} — afstand niet vast te stellen: coordinaten ontbreken"
