"""Naslag: welke dragers, functietitels en klanttypen kent de software.

Een innamesoftware die advies geeft, moet de dingen kennen waarover hij advies geeft. Deze
module houdt drie lijsten bij die in de optieboeken als aparte opties staan:

* **dragers** — waarmee wordt opgenomen en hoe snel leest dat uit (500-boek 101–120);
* **functietitels** — wie doet wat in een productiehuis, en welke rol dat in het dashboard is
  (500-boek 81–100);
* **branches** — voor welk soort klant wordt er gedraaid en wat vraagt die (500-boek 241–260).

Elke regel heeft een ``bron``: de standaard, de organisatie of de leveringsafspraak waar de regel
vandaan komt. De doorvoer per drager is de **nominale** waarde uit de specificatie; wat er in de
praktijk uit een kaart komt hangt ook van de lezer af, en dat zegt de software er dan ook bij. De
kopieersnelheid die het programma zelf meet is altijd de echte.

Deze module rekent niets met de hand uit wat uit een bestand komt: ``verwachte_kopieertijd`` is de
enige berekening en die is met een test vastgelegd.
"""
from __future__ import annotations

from dataclasses import dataclass, field

# Hoeveel van de nominale doorvoer je in de praktijk haalt. Een kaartlezer op een USB-3-poort of
# een volle schijf haalt de specificatiewaarde bijna nooit; 85% is een eerlijke verwachting.
RENDEMENT = 0.85

# Beschikbare soorten naslag, met het enkelvoud voor in een foutmelding: "Onbekende
# functietitel" leest beter dan "Onbekende rolle".
SOORTEN = ("dragers", "rollen", "branches")
_ENKELVOUD = {"dragers": "drager", "rollen": "functietitel", "branches": "branche"}


class NaslagError(ValueError):
    """Onbekende drager, functietitel of branche — met een voorstel dat er wel is."""


@dataclass(frozen=True)
class Drager:
    """Eén drager: kaart, schijf, tape of stick."""

    naam: str
    optie: int
    soort: str
    doorvoer_mb_s: float
    omschrijving: str
    advies: tuple[str, ...] = field(default_factory=tuple)
    bron: str = ""

    @property
    def nominaal(self) -> str:
        if not self.doorvoer_mb_s:
            return "onbekend"
        if self.doorvoer_mb_s >= 1000:
            return f"{self.doorvoer_mb_s / 1000:.1f} GB/s"
        return f"{self.doorvoer_mb_s:.0f} MB/s"


@dataclass(frozen=True)
class Rol:
    """Eén functietitel uit een productiehuis."""

    naam: str
    optie: int
    app_rol: str
    omschrijving: str
    bij_aflevering: str = ""
    bron: str = ""


@dataclass(frozen=True)
class Branche:
    """Eén soort klant, met wat die vraagt."""

    naam: str
    optie: int
    omschrijving: str
    eisen: tuple[str, ...] = field(default_factory=tuple)
    advies: tuple[str, ...] = field(default_factory=tuple)
    bron: str = ""


def _regels(blok: str) -> list[list[str]]:
    """Lees een blok van regels ``veld|veld|...``; lege regels en # vallen af."""
    uit = []
    for regel in blok.strip().splitlines():
        regel = regel.strip()
        if not regel or regel.startswith("#"):
            continue
        uit.append([deel.strip() for deel in regel.split("|")])
    return uit


def _delen(tekst: str) -> tuple[str, ...]:
    return tuple(deel.strip() for deel in tekst.split(";") if deel.strip())


# Naam|optie|soort|nominale doorvoer in MB/s|omschrijving|advies (met ; gescheiden)|bron
_DRAGERS = """
# --- kaarten (de dragers uit een camera) ---
CFexpress Type A|101|kaart|800|Compacte kaart met één PCIe-baan, gebruikt door de kleinere systeemcamera's, in CFexpress 2.0 tot circa 1000 MB/s.|Erg compact: raak de contacten niet aan en bewaar hem in het hoesje; niet sneller dan circa 800 MB/s verwachten.|https://www.compactflash.org/
CFexpress Type B|102|kaart|1500|Kaart met twee PCIe-banen, de opvolger van XQD en de standaard in veel cinema- en spiegelreflexcamera's.|Deze kaart vraagt een lezer op USB 3.2 of sneller; op een oude lezer leest hij niet sneller dan de poort toestaat.|https://www.compactflash.org/
SD UHS-I|103|kaart|104|De gewone SD-kaart; de meeste camera's op dit moment.|104 MB/s is de bovengrens van de hele weg: gebruik een UHS-II-lezer en kaart, anders duurt een volle kaart uren.|https://www.sdcard.org/developers/sd-standard-overview/speed-class/
SD UHS-II|104|kaart|312|SD-kaart met een extra rij contacten voor hogere doorvoer.|Alleen sneller met een UHS-II-lezer: kijk naar de tweede rij contacten.|https://www.sdcard.org/developers/sd-standard-overview/speed-class/
SD Express|105|kaart|985|SD-kaart met een PCIe-verbinding, de snelle opvolger van UHS-II.|Nieuwe generatie: controleer of de lezer SD Express aankan, anders valt hij terug op UHS-I.|https://www.sdcard.org/developers/sd-standard-overview/
microSD|106|kaart|104|Kleine kaart, vaak met een adapter gebruikt in actiecamera's en drones.|Werkt alleen in een adapter; die adapter is een extra storingsbron, dus liever rechtstreeks uitlezen.|https://www.sdcard.org/developers/sd-standard-overview/
CFast 2.0|107|kaart|600|Oudere maar snelle kaart op SATA, gebruikt door onder andere ARRI en Blackmagic.|SATA doorvoer: prima, maar de kaart wordt niet meer overal geleverd — houd hem apart.|https://www.compactflash.org/
XQD|108|kaart|1000|De voorloper van CFexpress Type B, in dezelfde behuizing.|Een XQD-lezer leest geen CFexpress Type B en omgekeerd; let op de vorm van de inkeping.|https://en.wikipedia.org/wiki/XQD_(memory_card)
SxS|109|kaart|440|De kaart van Sony voor de professionele camcorders, in twee maten.|De aanduiding SxS PRO+ gaat tot circa 440 MB/s; oudere SxS-1 haalt dat niet.|https://en.wikipedia.org/wiki/SxS
RED MINI-MAG|110|kaart|300|De eigen SSD-kaart van RED, in een eigen behuizing.|Eigendom van de camera: gebruik de RED-lezer en bewaar de kaart in de houder.|https://en.wikipedia.org/wiki/RED_Digital_Cinema
Codex Compact Drive|111|kaart|1000|De drager die Codex voor verscheidene cameramerken levert.|Dezelfde kaart in verschillende camera's: laat de kaart leeg aan de camera-eigenaar terug.|https://en.wikipedia.org/wiki/Codex_Digital
ARRI Codex|112|kaart|1000|De Codex Compact Drive die bij ARRI hoort, met camera-eigen gegevens.|De ARRI-bestandsnamen bevatten de rol en de clip: verander er niets aan, dan blijft de koppeling heel.|https://www.arri.com/
Atomos SSD|113|ssd|550|Een gewone SSD in de houder van een monitor-opnemer.|Let op de houder: de SSD moet hetzelfde bestandssysteem hebben als de opnemer verwacht.|https://en.wikipedia.org/wiki/Atomos_(company)
# --- schijven en banden (de dragers die de opname opneemt) ---
NVMe SSD|114|ssd|3000|Schijf op een PCIe-baan, de snelste bestemming en nu standaard.|Reken op de helft van de piek zolang de schijf warm is; schrijf nooit rechtstreeks van een langzame kaart naar een volle schijf.|https://nvmexpress.org/
SATA SSD|115|ssd|550|Schijf op SATA, trager dan NVMe maar overal in te bouwen.|De 550 MB/s is de bovengrens van de aansluiting; een kloon naar twee SATA-schijven tegelijk kan niet sneller.|https://sata-io.org/
Harddisk|116|schijf|150|Draaiende schijf, goedkoop per terabyte, vooral voor archief.|Een kaart naar een harde schijf kopiëren is traag: gebruik niet meer dan één bestand tegelijk en geen stromen.|https://sata-io.org/
LTO-9|117|tape|400|Lint met 18 TB per cassette, bedoeld voor bewaring op lange termijn.|Lint is geen werkschijf: archiveer op volgorde en houd de index bij de hand.|https://www.lto.org/
LTO-8|118|tape|360|De vorige generatie lint, 12 TB per cassette.|Een LTO-8-lint is niet in een LTO-7-speler te lezen; houd de generaties bij elkaar in de kast.|https://www.lto.org/
USB-stick|119|stick|100|Stick met flash, klein en goedkoop.|Niet voor een productieopname die je maar één keer kunt maken; hooguit voor een proefkopie.|https://www.usb.org/
Losse camerakaart met eigen formattering|120|kaart|0|Een kaart die de camera op een eigen manier heeft beschreven, zodat er geen standaardformaat te herkennen is.|Formattering zegt niets over de bestanden: neem de hele kaart mee en laat de software de snelheid meten in plaats van gokken.|https://www.compactflash.org/
"""

# Naam|optie|dashboardrol|omschrijving|wat de titel bij de aflevering doet|bron
_ROLLEN = """
Producent|81|kijker|Opdrachtgever of producent: keurt het geheel goed en hoeft alleen het overzicht te zien.|Kijkt het afleverbewijs na en tekent, maar raakt het materiaal niet aan.|https://nl.wikipedia.org/wiki/Filmproducent
Productieleider|82|beheerder|Regelt de draaidag en de mensen: planning, kaarten en afspraken.|Mag de planning en de kaarten in het systeem zetten; het materiaal alleen laten staan.|https://nl.wikipedia.org/wiki/Productieleider
Productieassistent|83|operator|Handen vrij: kaarten ophalen, wisselen en wegzetten.|Doet de ingest; mag niets weggooien en geen instellingen veranderen.|https://en.wikipedia.org/wiki/Production_assistant
Digital Imaging Technician|84|operator|De DIT bewaakt het beeldtechnische deel op de set en het kopiëren van kaarten.|Doet de ingest, controleert de kopie en meldt een afwijking meteen.|https://en.wikipedia.org/wiki/Digital_imaging_technician
Datawranger|85|operator|Uitsluitend de gegevens: kaarten leeghalen, controleren en archiveren.|Doet de ingest en de controle; is degene die het afleverbewijs opmaakt.|https://en.wikipedia.org/wiki/Digital_imaging_technician
Editor|86|kijker|Monteert het materiaal na de draaidag.|Haalt de gecontroleerde kopie op; hoeft geen rechten op de kaarten.|https://nl.wikipedia.org/wiki/Filmcrew
Assistent-editor|87|kijker|Zet het materiaal klaar voor de montage en houdt de mapstructuur bij.|Werkt in dezelfde mapstructuur; mag niets hernoemen.|https://nl.wikipedia.org/wiki/Filmcrew
Kleurist|88|kijker|Geeft het beeld de uiteindelijke kleur.|Heeft het oorspronkelijke materiaal nodig, niet de omgezette versie: gebruik de gecontroleerde kopie.|https://en.wikipedia.org/wiki/Colorist
Geluidsman|89|kijker|Neemt het geluid apart op, met een eigen tijdcode.|Levert losse geluidsbestanden met dezelfde tijdcode als het beeld.|https://nl.wikipedia.org/wiki/Filmcrew
Mixage|90|kijker|Werkt het geluid af en legt de eindmix vast.|Heeft de geluidssporen en de tijdcode nodig; laat de beelden er niet voor omzetten.|https://nl.wikipedia.org/wiki/Filmcrew
Regisseur|91|kijker|Bepaalt wat er opgenomen wordt.|Kijkt het materiaal na; hoeft niets te kunnen aanpassen.|https://nl.wikipedia.org/wiki/Regisseur
Director of Photography|92|kijker|Verantwoordelijk voor het camerawerk en de instellingen waarmee gedraaid is.|Wil de opname precies zoals hij uit de camera komt, inclusief de metagegevens.|https://en.wikipedia.org/wiki/Director_of_photography
Camera-assistent|93|operator|Wisselt de kaarten en houdt de camera bij.|Doet de ingest; krijgt het kaartnummer te zien en meldt een volle kaart.|https://nl.wikipedia.org/wiki/Filmcrew
Script|94|kijker|Houdt bij wat er per opname is gedraaid.|Controleert of alle opnamen uit het script er zijn; leest, schrijft niet.|https://nl.wikipedia.org/wiki/Filmcrew
Klant|95|kijker|De eindopdrachtgever, vaak zonder technische kennis.|Krijgt het klantportaal en het afleverbewijs in gewone taal.|https://nl.wikipedia.org/wiki/Klant
Eindredacteur|96|controleur|Beoordeelt of de levering aan de eisen voldoet.|Controleert de kopie en het afleverbewijs en mag een afkeuring vastleggen.|https://nl.wikipedia.org/wiki/Eindredacteur
Omroeptechnicus|97|controleur|Beoordeelt het materiaal op uitzendspecificaties.|Controleert specificaties en tijdcode; mag controle uitvoeren maar niet innemen.|https://www.npo.nl/
IT-beheerder|98|beheerder|Beheert de machines, de accounts en de rechten.|Beheert gebruikers en instellingen; neemt zelf geen kaarten in.|https://nl.wikipedia.org/wiki/Systeembeheerder
Stagiair|99|kijker|Leert het vak en mag meekijken.|Alleen lezen: geen ingest, geen gebruikersbeheer.|https://en.wikipedia.org/wiki/Internship
Externe leverancier|100|kijker|Een bedrijf dat materiaal aanlevert of ophaalt.|Mag alleen de eigen map zien; geen toegang tot andere producties.|https://nl.wikipedia.org/wiki/Leverancier
"""

# Naam|optie|omschrijving|eisen (met ; gescheiden)|advies (met ; gescheiden)|bron
_BRANCHES = """
Omroep|241|Radiostilte en televisie: werkt met vaste leveringsspecificaties per zender.|beeldformaat, beeldverhouding en tijdcode volgens de zenderspecificatie; leveringsnota erbij|Vraag de specificaties van de zender op vóór de draaidag; lever het afleverbewijs mee.|https://www.npo.nl/
Nieuws|242|Draait het materiaal dezelfde dag uit: tijd om te controleren is er nauwelijks.|vandaag geleverd, vaak ruw materiaal|Gebruik de kortste weg: niet omzetten, direct gecontroleerd terugschrijven en de tijdcode laten staan.|https://nl.wikipedia.org/wiki/Omroep
Sport|243|Veel uren materiaal van meerdere camera's per dag.|meerdere camera's, lange opnamen, tijdcode onderling gelijk|Verwacht veel en langzame kaarten; begin meteen na de wedstrijd en houd de camera's uit elkaar.|https://nl.wikipedia.org/wiki/Sportjournalistiek
Documentaire|244|Draait lang en levert veel uren materiaal op.|alles bewaren, ook wat niet gebruikt wordt|Nooit iets weggooien: de hele kaart meenemen en de oorspronkelijke mappen intact laten.|https://nl.wikipedia.org/wiki/Documentaire
Commercieel|245|Korte draaidagen met hoge eisen aan het beeld.|hoge resolutie en kleurruimte, weinig speelruimte|Kleurruimte en beeldformaat niet omzetten; de kleurist werkt met het origineel.|https://nl.wikipedia.org/wiki/Reclame
Corporate|246|Bedrijfsfilms en opleidingsmateriaal, vaak zonder technische klant.|overdraagbaar bestand, afspraken over hergebruik|Lever een bestand dat ook over twee jaar nog te openen is; geen verborgen montageproject.|https://nl.wikipedia.org/wiki/Corporate_film
Bruiloft|247|Eenmalige gebeurtenis die niet over kan: de klant is geen technicus.|nooit een opname kwijtraken, tweede kopie verplicht|Altijd twee kopieën en de klant zelf laten narekenen met het klantportaal.|https://nl.wikipedia.org/wiki/Bruiloft
Muziekvideo|248|Korte, intensieve draaidagen met veel kleurwerk.|kleurruimte en framerate volgens afspraak, projectbestanden erbij|Lever naast het beeld ook de projectbestanden; de montage gaat er direct mee verder.|https://nl.wikipedia.org/wiki/Muziekvideo
Speelfilm|249|Meerdere camera's, strikte afspraken over tijdcode en naamgeving.|tijdcode gelijk tussen camera's en geluid, vaste naamgeving|Zet de tijdcode centraal: één afwijking betekent uren zoeken in de montage.|https://nl.wikipedia.org/wiki/Speelfilm
Serie|250|Terugkerende afleveringen met dezelfde structuur.|dezelfde mapstructuur per aflevering|Houd de mapstructuur per aflevering gelijk aan de vorige, anders raakt de montage in de war.|https://nl.wikipedia.org/wiki/Televisieserie
Animatie|251|Beeld voor beeld, dus veel losse bestanden.|beeldreeksen aaneengesloten, geen gaten in de nummering|Controleer de nummering; de software meldt gaten tussen de beeldjes.|https://nl.wikipedia.org/wiki/Animatie
Fashion|252|Korte shoots met veel beeld per uur.|hoge resolutie, korte oplevertijd|Veel kleine bestanden: laat de software klein-eerst kopiëren zodat je snel kunt beginnen.|https://nl.wikipedia.org/wiki/Mode
Vastgoed|253|Grote aantallen korte opnamen per woning.|veel kleine bestanden, vaste mappen per woning|Gebruik vaste mappen per adres en controleer de aantallen per woning.|https://nl.wikipedia.org/wiki/Vastgoed
Overheid|254|Werkt volgens inkoop- en beveiligingsregels.|geen openbare cloud, aantoonbare herkomst en bewaring|Gebruik een bestemming die de opdrachtgever heeft goedgekeurd; leg vast wie wanneer bij het materiaal kon.|https://www.rijksoverheid.nl/
Onderwijs|255|Beeld met mensen erin, vaak minderjarig.|geen persoonsgegevens in bestandsnamen, zorgvuldige bewaring|Zet geen namen van leerlingen in bestandsnamen of mappen.|https://www.autoriteitpersoonsgegevens.nl/
Zorg|256|Beeld uit een omgeving met patiëntgegevens.|geen persoonsgegevens, geen cloud zonder afspraak|Neem alleen beeld mee: geen papieren of schermafdrukken met gegevens.|https://www.autoriteitpersoonsgegevens.nl/
Sportclub|257|Draait met vrijwilligers en eenvoudige apparatuur.|eenvoudige bediening, duidelijke knoppen|Gebruik de kioskmodus met grote knoppen; de invoer moet zonder uitleg te doen zijn.|https://nl.wikipedia.org/wiki/Sportclub
Kerkgenootschap|258|Diensten, vaak met livestream ernaast.|opname en uitzending tegelijk, vaste tijden|Neem lokaal op en stream apart: een stream is geen bewaarkopie.|https://nl.wikipedia.org/wiki/Kerkdienst
Evenement|259|Alles gebeurt in één dag, de oplevering vaak de volgende ochtend.|dezelfde dag veiligstellen, oplevering 's ochtends|Draai na het evenement direct door: de klant wacht de volgende ochtend op het materiaal.|https://nl.wikipedia.org/wiki/Evenement
Livestream|260|Er wordt uitgezonden en opgenomen tegelijk.|opname lokaal, tijdcode voor het terugzoeken|Laat de opname lokaal lopen, ook als de verbinding uitvalt; de stream is geen reservekopie.|https://nl.wikipedia.org/wiki/Livestream
"""


def _parse_dragers(blok: str) -> tuple[Drager, ...]:
    return tuple(
        Drager(naam=rij[0], optie=int(rij[1]), soort=rij[2], doorvoer_mb_s=float(rij[3]),
               omschrijving=rij[4], advies=_delen(rij[5]), bron=rij[6])
        for rij in _regels(blok)
    )


def _parse_rollen(blok: str) -> tuple[Rol, ...]:
    return tuple(
        Rol(naam=rij[0], optie=int(rij[1]), app_rol=rij[2], omschrijving=rij[3],
            bij_aflevering=rij[4], bron=rij[5])
        for rij in _regels(blok)
    )


def _parse_branches(blok: str) -> tuple[Branche, ...]:
    return tuple(
        Branche(naam=rij[0], optie=int(rij[1]), omschrijving=rij[2], eisen=_delen(rij[3]),
                advies=_delen(rij[4]), bron=rij[5])
        for rij in _regels(blok)
    )


DRAGERS: tuple[Drager, ...] = _parse_dragers(_DRAGERS)
ROLLEN: tuple[Rol, ...] = _parse_rollen(_ROLLEN)
BRANCHES: tuple[Branche, ...] = _parse_branches(_BRANCHES)

_PER_SOORT = {"dragers": DRAGERS, "rollen": ROLLEN, "branches": BRANCHES}


def alles(soort: str) -> tuple:
    """Alles van één soort, met een nette fout bij een onbekend soort."""
    if soort not in _PER_SOORT:
        raise NaslagError(f"Onbekend soort '{soort}'. Kies uit: {', '.join(SOORTEN)}.")
    return _PER_SOORT[soort]


def _vind(naam: str, regels: tuple, soort: str):
    """Zoek op naam (niet hoofdlettergevoelig) en noem alternatieven als het niet klopt."""
    if not naam:
        raise NaslagError(f"Geen {_ENKELVOUD[soort]} opgegeven.")
    kaal = naam.strip().casefold()
    for regel in regels:
        if regel.naam.casefold() == kaal:
            return regel
    # Iets vergeten, bijvoorbeeld 'CFexpress' of 'camerakaart'?
    voorstellen = [r.naam for r in regels if kaal in r.naam.casefold() or r.naam.casefold() in kaal]
    if not voorstellen:
        eerste = kaal.split()[0][:4]
        voorstellen = [r.naam for r in regels if r.naam.casefold().startswith(eerste)]
    tip = f" Bedoelde je: {', '.join(voorstellen[:4])}?" if voorstellen else ""
    raise NaslagError(f"Onbekende {_ENKELVOUD[soort]} '{naam}'.{tip} "
                      f"Kies uit: {', '.join(r.naam for r in regels[:3])}, …")


def drager(naam: str) -> Drager:
    return _vind(naam, DRAGERS, "dragers")


def rol(naam: str) -> Rol:
    return _vind(naam, ROLLEN, "rollen")


def branche(naam: str) -> Branche:
    return _vind(naam, BRANCHES, "branches")


def rol_voor_functietitel(naam: str) -> str:
    """Welke dashboardrol hoort bij deze functietitel."""
    return rol(naam).app_rol


def functietitels_voor(app_rol: str) -> list[str]:
    """Alle functietitels die bij een dashboardrol horen."""
    return [r.naam for r in ROLLEN if r.app_rol == app_rol]


def verwachte_kopieertijd(bytes_: int, drager_naam: str, *,
                          rendement: float = RENDEMENT) -> float | None:
    """Hoeveel seconden het kost om deze hoeveelheid van die drager te lezen.

    ``None`` als de doorvoer van de drager niet bekend is — dan is een schatting een gok en die
    maken we niet.
    """
    soort = drager(drager_naam)
    if not soort.doorvoer_mb_s:
        return None
    mb = bytes_ / 1_000_000
    return mb / (soort.doorvoer_mb_s * rendement)


def duur_tekst(seconden: float | None) -> str:
    """Leesbare duur, bijvoorbeeld '1 uur 12 min'."""
    if seconden is None:
        return "onbekend"
    if seconden < 90:
        return f"{seconden:.0f} sec"
    minuten = seconden / 60
    if minuten < 90:
        return f"{minuten:.0f} min"
    uren = minuten / 60
    return f"{uren:.1f} uur".replace(".0 uur", " uur")


def advies_voor_drager(drager_naam: str, *, bytes_: int = 0) -> list[str]:
    """Advies voor deze drager, inclusief de verwachte leestijd als de omvang bekend is."""
    soort = drager(drager_naam)
    regels = [f"{soort.naam} ({soort.soort}, nominaal {soort.nominaal}): {soort.omschrijving}"]
    regels += [f"- {punt}" for punt in soort.advies]
    if bytes_:
        verwacht = verwachte_kopieertijd(bytes_, drager_naam)
        if verwacht is None:
            regels.append("- Van deze drager is geen nominale doorvoer bekend: meet de snelheid "
                          "tijdens het kopiëren in plaats van te rekenen.")
        else:
            regels.append(f"- {bytes_ / 1e9:.1f} GB lezen duurt bij deze doorvoer ongeveer "
                          f"{duur_tekst(verwacht)} (op {RENDEMENT:.0%} van de specificatie).")
    regels.append(f"- Bron: {soort.bron}")
    return regels


def advies_voor_branche(naam: str) -> list[str]:
    """Wat deze branche vraagt, met de bron erbij."""
    soort = branche(naam)
    regels = [f"{soort.naam}: {soort.omschrijving}"]
    if soort.eisen:
        regels.append(f"- Let op: {'; '.join(soort.eisen)}")
    regels += [f"- {punt}" for punt in soort.advies]
    regels.append(f"- Bron: {soort.bron}")
    return regels


def _afkappen(tekst: str, breedte: int) -> str:
    return tekst if len(tekst) <= breedte else tekst[: breedte - 1] + "…"


def tabel(soort: str) -> list[str]:
    """De hele lijst als leesbare regels, met per regel de bron erbij."""
    if soort == "dragers":
        regels = [f"{'DRAGER':<42}{'SOORT':<8}{'NOMINAAL':>10}  BEWAARADVIES"]
        for d in DRAGERS:
            advies = d.advies[0] if d.advies else d.omschrijving
            regels.append(f"{_afkappen(d.naam, 41):<42}{d.soort:<8}{d.nominaal:>10}  "
                          f"{_afkappen(advies, 60)}")
        return regels
    if soort == "rollen":
        regels = [f"{'FUNCTIETITEL':<32}{'ROL IN HET DASHBOARD':<22}WAT DE TITEL DOET"]
        for r in ROLLEN:
            regels.append(f"{_afkappen(r.naam, 31):<32}{r.app_rol:<22}{_afkappen(r.omschrijving, 60)}")
        return regels
    if soort == "branches":
        regels = [f"{'BRANCHE':<22}WAT ER GEVRAAGD WORDT"]
        for b in BRANCHES:
            regels.append(f"{_afkappen(b.naam, 21):<22}{_afkappen('; '.join(b.eisen), 78)}")
        return regels
    raise NaslagError(f"Onbekend soort '{soort}'. Kies uit: {', '.join(SOORTEN)}.")


def bronnen(soort: str) -> list[str]:
    """Alle bronnen van één soort, ontdubbeld — om na te lopen of ze nog kloppen."""
    return sorted({regel.bron for regel in alles(soort) if regel.bron})
