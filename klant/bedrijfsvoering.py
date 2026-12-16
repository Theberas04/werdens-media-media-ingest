"""Bedrijfsvoering en dienstverlening: groep O van het 250-boek (opties 236-250).

Deze module gaat over de vraag die naast de techniek komt te staan: *hoe zet ik
dit als bedrijf neer — welke diensten verkoop ik, wat kost het, en hoe leg ik
afspraken en bewijs vast?*

Elke optie is een echte berekening of bouwt een bestand op, geen tabel met alleen
tekst. Wat er al staat wordt geleend in plaats van overgetypt:

* de tarieven, de pakketten en de kostenberekening komen uit `tarieven.py`;
* de verdienmodellen, de offerte, het contract en de groeiplanning komen uit
  `commercie.py`.

Daarmee is er één prijslijst en één rekenwijze om te onderhouden. Bedragen,
tarieven en het btw-percentage zijn invoer van de aanroeper of komen uit
`tarieven.py`; de software verzint er nooit zelf een.

Optie 246 (facturatie-overzicht) heeft de status **af** en is daarom niet
opnieuw gebouwd; `beschrijf()` zegt dat er ook bij.

De functies die een bestand wegschrijven (244, 245, 250) schrijven alleen in de
map die de aanroeper zelf aanwijst en weigeren als die map niet bestaat.
"""
from __future__ import annotations

import math
from datetime import date, datetime, timedelta
from pathlib import Path

from klant import commercie
from klant import tarieven
#: Het btw-percentage uit de prijslijst, zodat er één percentage is.
BTW = tarieven.TARIEVEN["btw_percentage"]

#: De veertien opties van groep O (246 is al af), met nummer, titel en de functie
#: die het echte werk doet.
OPTIES: tuple[tuple[int, str, str], ...] = (
    (236, "Prijslijst per dienst", "prijslijst_per_dienst"),
    (237, "Kosten per draaidag", "kosten_per_draaidag"),
    (238, "Pakketten", "pakketten"),
    (239, "Abonnement", "maandabonnement"),
    (240, "Licentiemodel", "licentiemodel"),
    (241, "Proefperiode", "proefperiode"),
    (242, "Servicecontract", "servicecontract"),
    (243, "Afspraken bij haast of storing", "storingafspraken"),
    (244, "Bewijs voor de verzekeraar", "verzekeringsbewijs"),
    (245, "Oplevering aan de eindklant", "oplevering_eindklant"),
    (247, "Groeiplanning", "capaciteitsplanning"),
    (248, "Onderscheidend vermogen", "onderscheidend_vermogen"),
    (249, "Opleiding en instructie", "opleidingsplan"),
    (250, "Demonstratiemodus", "demonstratiemodus"),
)


def _euro(bedrag: float) -> str:
    """Een bedrag als leesbare euro-tekst met twee decimalen."""
    return f"€ {round(bedrag, 2):.2f}"


def _veilige_naam(tekst: str) -> str:
    """Een bestandsnaam zonder rare tekens, zodat er niets buiten de map belandt."""
    return "".join(teken if teken.isalnum() or teken in "-_" else "_"
                   for teken in (tekst or "zonder-naam"))


# --------------------------------------------------------------------------
# 236-238: de prijslijst, de draaidag en de pakketten
# --------------------------------------------------------------------------

def prijslijst_per_dienst(prijzen: dict | None = None) -> dict:
    """236 — Elke dienst als losse post met tarief, btw en totaalprijs.

    Innemen, archiveren en uploaden staan als aparte posten, net als de uren op
    locatie en de voorrijkosten. De tarieven komen uit `tarieven.py`; de btw wordt
    er hier bijgerekend zodat de aanroeper zowel de prijs exclusief als inclusief
    btw heeft.
    """
    prijzen = dict(prijzen or tarieven.TARIEVEN)
    btw = float(prijzen["btw_percentage"])
    diensten = []
    for sleutel, (omschrijving, eenheid) in tarieven.OMSCHRIJVINGEN.items():
        tarief = float(prijzen[sleutel])
        diensten.append({
            "dienst": omschrijving,
            "eenheid": eenheid,
            "tarief_excl": round(tarief, 2),
            "btw": round(tarief * btw / 100, 2),
            "tarief_incl": round(tarief * (1 + btw / 100), 2),
        })
    return {"diensten": diensten, "btw_percentage": btw, "aantal": len(diensten),
            "tekst": (f"{len(diensten)} diensten, bedragen exclusief btw; "
                      f"btw {btw:g}%.")}


def kosten_per_draaidag(terabytes: float, *, uren: float = 0.0,
                        voorrijkosten: bool = False, prijzen: dict | None = None) -> dict:
    """237 — Vooraf een indicatie van de opslag- en uploadkosten van een draaidag.

    De volledige berekening komt uit `tarieven.bereken_kosten`; deze functie licht
    er de opslag- en uploadposten uit, want dat zijn voor de klant de kosten die
    doorlopen. Bedragen, tarief en btw komen uit de prijslijst.
    """
    berekening = tarieven.bereken_kosten(terabytes=terabytes, uren=uren,
                                         voorrijkosten=voorrijkosten, tarieven=prijzen)
    opslagposten = [post for post in berekening["posten"]
                    if post["omschrijving"] in ("Archiveren en bewaren", "Uploaden naar de cloud")]
    opslag_en_upload = round(sum(post["bedrag"] for post in opslagposten), 2)
    return {"berekening": berekening, "posten": berekening["posten"],
            "opslag_en_upload": opslag_en_upload, "subtotaal": berekening["subtotaal"],
            "totaal": berekening["totaal"],
            "tekst": (f"Draaidag van {terabytes:g} TB: opslag en upload samen "
                      f"{_euro(opslag_en_upload)} exclusief btw; totaal inclusief btw "
                      f"{_euro(berekening['totaal'])}.")}


def pakketten(prijzen: dict | None = None) -> dict:
    """238 — De vaste combinaties naast de losse posten, met het voordeel erbij.

    Voor elk pakket wordt uitgerekend wat dezelfde inhoud als losse posten zou
    kosten, zodat het voordeel een echt getal is en geen belofte. De pakketten en
    tarieven komen uit `tarieven.py`.
    """
    prijzen = dict(prijzen or tarieven.TARIEVEN)
    uit = []
    for sleutel, keuze in tarieven.PAKKETTEN.items():
        los = tarieven.bereken_kosten(terabytes=keuze["grens_tb"], uren=keuze["grens_uren"],
                                      voorrijkosten=True, tarieven=prijzen)
        voordeel = round(los["subtotaal"] - keuze["prijs"], 2)
        uit.append({
            "sleutel": sleutel,
            "naam": keuze["naam"],
            "prijs": round(keuze["prijs"], 2),
            "grens_tb": keuze["grens_tb"],
            "grens_uren": keuze["grens_uren"],
            "inhoud": list(keuze["inhoud"]),
            "losse_posten": los["subtotaal"],
            "voordeel": voordeel,
            "per_tb": round(keuze["prijs"] / keuze["grens_tb"], 2),
        })
    grootste = max((k["voordeel"] for k in uit), default=0.0)
    return {"pakketten": uit,
            "tekst": (f"{len(uit)} pakketten; het grootste voordeel ten opzichte van "
                      f"losse posten is {_euro(grootste)}.")}


# --------------------------------------------------------------------------
# 239-243: verdienmodel en afspraken
# --------------------------------------------------------------------------

def maandabonnement(posten: list[dict], *, maanden: int = 12) -> dict:
    """239 — Maandelijkse opslag en dienstverlening, met de jaaromrekening erbij.

    Elke post heeft `naam` en `bedrag_per_maand`. Het maandbedrag is de som van de
    posten; het jaaroverzicht komt uit `commercie.abonnement`, zodat abonnement en
    licentie op dezelfde manier worden gerekend.
    """
    if maanden <= 0:
        raise ValueError("Het aantal maanden moet groter dan nul zijn.")
    regels = []
    for post in posten:
        bedrag = float(post.get("bedrag_per_maand", 0.0))
        if bedrag < 0:
            raise ValueError("Een maandbedrag mag niet negatief zijn.")
        regels.append({"naam": post.get("naam", "?"), "bedrag_per_maand": round(bedrag, 2)})
    per_maand = round(sum(regel["bedrag_per_maand"] for regel in regels), 2)
    jaren = max(1, math.ceil(maanden / 12))
    jaarlijks = commercie.abonnement(per_maand, jaren=jaren)
    totaal = round(per_maand * maanden, 2)
    return {"regels": regels, "per_maand": per_maand, "maanden": maanden,
            "totaal": totaal, "jaarlijks": jaarlijks,
            "tekst": (f"Abonnement van {_euro(per_maand)} per maand is {_euro(totaal)} "
                      f"over {maanden} maanden; op jaarbasis "
                      f"{_euro(jaarlijks['per_jaar'])}.")}


def licentiemodel(prijs_per_maand: float, prijs_per_jaar: float, prijs_eenmalig: float,
                  *, jaren: int = 3, onderhoud_per_jaar: float = 0.0) -> dict:
    """240 — Abonnement, jaarlicentie en eenmalige licentie naast elkaar.

    De drie modellen en het omslagpunt komen uit `commercie.licentievergelijking`.
    Daar bovenop wijst deze functie het model aan dat over de gekozen jaren het
    goedkoopst uitkomt, zodat de keuze niet aan een gevoel hangt.
    """
    uit = commercie.licentievergelijking(prijs_per_maand, prijs_per_jaar, prijs_eenmalig,
                                         jaren=jaren, onderhoud_per_jaar=onderhoud_per_jaar)
    totalen = {
        "abonnement": uit["abonnement"]["totaal"],
        "jaarlicentie": uit["jaarlicentie"]["totaal"],
        "eenmalig": uit["eenmalige_licentie"]["totaal"],
    }
    goedkoopst = min(totalen, key=totalen.get)
    uit["totalen"] = totalen
    uit["goedkoopst"] = goedkoopst
    uit["tekst"] += f" Goedkoopst over {jaren} jaar: {goedkoopst}."
    return uit


def proefperiode(start: str, *, dagen: int = 30, nu: date | None = None,
                 herinnering_dagen: int = 5) -> dict:
    """241 — De proefperiode met een echte einddatum en een herinnering.

    De periode zelf komt uit `commercie.proefperiode`; daar komt de datum bij
    waarop je de klant vóór het einde even herinnert, zodat de proef niet
    stilletjes overgaat in niets.
    """
    if herinnering_dagen < 0:
        raise ValueError("Het aantal herinneringsdagen mag niet negatief zijn.")
    uit = commercie.proefperiode(start, dagen=dagen, nu=nu)
    einde = datetime.strptime(uit["eind"], "%Y-%m-%d").date()
    herinner_op = einde - timedelta(days=herinnering_dagen)
    uit["herinnering_op"] = herinner_op.isoformat()
    uit["tekst"] += f" Herinnering op {herinner_op.isoformat()}."
    return uit


def servicecontract(contract_per_jaar: float, *, jaren: int = 3, startjaar: int | None = None,
                    verhoging_percentage: float = 0.0,
                    btw_percentage: float | None = None) -> dict:
    """242 — Het servicecontract met jaarlijkse indexatie en de btw erbij.

    De jaarlijkse bedragen komen uit `commercie.servicecontract`; hier komt het
    totaal inclusief btw bij, met het percentage uit de prijslijst tenzij de
    aanroeper er zelf een opgeeft.
    """
    uit = commercie.servicecontract(contract_per_jaar, jaren=jaren, startjaar=startjaar,
                                    verhoging_percentage=verhoging_percentage)
    btw = BTW if btw_percentage is None else btw_percentage
    uit["btw_percentage"] = btw
    uit["totaal_incl"] = round(uit["totaal"] * (1 + btw / 100), 2)
    uit["tekst"] += f" Inclusief {btw:g}% btw: {_euro(uit['totaal_incl'])}."
    return uit


def storingafspraken(situaties: list[dict]) -> dict:
    """243 — Wie doet wat als het misgaat, in volgorde van urgentie.

    Elke situatie heeft `naam`, `reactietijd_uren`, `wie` en `maatregel`. De
    functie zet ze op volgorde van kortste reactietijd (het ernstigste eerst) en
    rekent de langste reactietijd uit die de klant in het slechtste geval mag
    verwachten — vooraf vastgelegd, niet pas als het misgaat.
    """
    if not situaties:
        raise ValueError("Geef minstens één situatie op om afspraken over te maken.")
    regels = []
    for situatie in situaties:
        reactietijd = float(situatie.get("reactietijd_uren", 0.0))
        if reactietijd < 0:
            raise ValueError("Een reactietijd mag niet negatief zijn.")
        regels.append({
            "naam": situatie.get("naam", "?"),
            "reactietijd_uren": round(reactietijd, 2),
            "wie": situatie.get("wie", "?"),
            "maatregel": situatie.get("maatregel", ""),
        })
    regels.sort(key=lambda regel: regel["reactietijd_uren"])
    langste = max(regel["reactietijd_uren"] for regel in regels)
    return {"regels": regels, "aantal": len(regels), "langste_reactietijd_uren": langste,
            "tekst": (f"{len(regels)} situaties vastgelegd; de langste reactietijd "
                      f"is {langste:g} uur.")}


# --------------------------------------------------------------------------
# 244-245: bewijs en oplevering, met een bestand erbij
# --------------------------------------------------------------------------

def verzekeringsbewijs(producties: list[dict], *, herbouwwaarde_per_tb: float,
                       bewaartermijn_dagen: int, map_: str | Path) -> dict:
    """244 — Het bewijs dat materiaal veilig bewaard blijft, met de verzekerde waarde.

    Elke productie heeft `naam` en `terabytes`. De verzekerde waarde is het aantal
    terabytes maal de herbouwwaarde per terabyte — beide door de aanroeper
    opgegeven, zodat er geen bedrag wordt verzonnen. Het bewijs wordt als
    tekstbestand weggeschreven in de map die je aanwijst; bestaat die niet, dan
    weigert de functie in plaats van ergens anders te schrijven.
    """
    if herbouwwaarde_per_tb < 0:
        raise ValueError("De herbouwwaarde mag niet negatief zijn.")
    if bewaartermijn_dagen <= 0:
        raise ValueError("De bewaartermijn moet groter dan nul zijn.")
    map_ = Path(map_)
    if not map_.is_dir():
        raise NotADirectoryError(f"{map_} bestaat niet; er wordt nergens anders geschreven.")
    regels, totaal_tb = [], 0.0
    for productie in producties:
        tb = float(productie.get("terabytes", 0.0))
        if tb < 0:
            raise ValueError("Het aantal terabytes mag niet negatief zijn.")
        regels.append({"naam": productie.get("naam", "?"), "terabytes": round(tb, 3),
                       "waarde": round(tb * herbouwwaarde_per_tb, 2)})
        totaal_tb = round(totaal_tb + tb, 3)
    totaal_waarde = round(totaal_tb * herbouwwaarde_per_tb, 2)
    inhoud = ["Bewijs van veilige bewaring", "",
              f"Opgesteld op: {date.today().isoformat()}",
              f"Bewaartermijn: {bewaartermijn_dagen} dagen",
              f"Herbouwwaarde: {_euro(herbouwwaarde_per_tb)} per TB", "",
              "Productie                     TB        Verzekerde waarde"]
    for regel in regels:
        inhoud.append(f"  {regel['naam']:<28}{regel['terabytes']:>6.3f}    {_euro(regel['waarde'])}")
    inhoud += ["",
               f"Totaal: {totaal_tb:g} TB, verzekerde waarde {_euro(totaal_waarde)}.", "",
               "Het materiaal staat op twee schijven en blijft minimaal de",
               "genoemde bewaartermijn beschikbaar."]
    bestand = map_ / "verzekeringsbewijs.txt"
    bestand.write_text("\n".join(inhoud) + "\n", encoding="utf-8")
    return {"regels": regels, "totaal_tb": totaal_tb, "totaal_waarde": totaal_waarde,
            "bewaartermijn_dagen": bewaartermijn_dagen, "bestand": str(bestand),
            "tekst": (f"Bewijs met {len(regels)} producties, {totaal_tb:g} TB, verzekerde "
                      f"waarde {_euro(totaal_waarde)} in {bestand.name}.")}


def oplevering_eindklant(klant: str, regels: list[dict], *, map_: str | Path,
                         btw_percentage: float | None = None) -> dict:
    """245 — De oplevering aan de eindklant, met de kosten en een leveringsnota.

    De regels zijn dezelfde als bij `commercie.offerte` (`omschrijving`, `aantal`,
    `tarief`). De bedragen en de btw komen uit die offerte — er wordt niets dubbel
    gerekend — en deze functie maakt er de leveringsnota van en schrijft die weg in
    de map die je aanwijst.
    """
    map_ = Path(map_)
    if not map_.is_dir():
        raise NotADirectoryError(f"{map_} bestaat niet; er wordt nergens anders geschreven.")
    offerte = commercie.offerte(regels, btw_percentage=btw_percentage, klant=klant)
    inhoud = ["Leveringsnota", "", f"Klant: {klant or '-'}",
              f"Datum: {date.today().isoformat()}", "", "Geleverd materiaal:"]
    for regel in offerte["regels"]:
        inhoud.append(f"  {regel['omschrijving']}: {regel['aantal']:g} × "
                      f"{_euro(regel['tarief'])} = {_euro(regel['bedrag'])}")
    inhoud += ["", f"Subtotaal: {_euro(offerte['subtotaal'])}",
               f"Btw {offerte['btw_percentage']:g}%: {_euro(offerte['btw'])}",
               f"Totaal: {_euro(offerte['totaal'])}", "",
               "Handtekening ontvanger: ______________________"]
    bestand = map_ / f"leveringsnota-{_veilige_naam(klant)}.txt"
    bestand.write_text("\n".join(inhoud) + "\n", encoding="utf-8")
    return {"offerte": offerte, "bestand": str(bestand),
            "tekst": (f"Leveringsnota voor {klant or 'de klant'} met "
                      f"{len(offerte['regels'])} posten, totaal {_euro(offerte['totaal'])}.")}


# --------------------------------------------------------------------------
# 247-250: groei, onderscheid, opleiding en demo
# --------------------------------------------------------------------------

def capaciteitsplanning(start_tb: float, groei_percentage: float, *, capaciteit_tb: float,
                        jaren: int = 5, startjaar: int | None = None) -> dict:
    """247 — Wanneer is een tweede innamemachine nodig.

    De volumegroei komt uit `commercie.groeiplanning`: dezelfde groeifactor, maar
    nu op terabytes in plaats van op omzet. Zodra het verwachte volume in een jaar
    boven de capaciteit van één machine uitkomt, wijst de functie dat jaar aan.
    """
    if capaciteit_tb <= 0:
        raise ValueError("De capaciteit moet groter dan nul zijn.")
    groei = commercie.groeiplanning(start_tb, groei_percentage, jaren=jaren, startjaar=startjaar)
    regels, nodig = [], None
    for regel in groei["regels"]:
        volume = round(regel["omzet"], 3)
        boven = volume > capaciteit_tb
        if boven and nodig is None:
            nodig = regel["jaar"]
        regels.append({"jaar": regel["jaar"], "volume_tb": volume, "boven_capaciteit": boven})
    return {"regels": regels, "capaciteit_tb": capaciteit_tb, "tweede_machine_jaar": nodig,
            "tekst": ("Binnen deze periode past het volume op één machine."
                      if nodig is None else
                      f"In {nodig} komt het volume boven de capaciteit van {capaciteit_tb:g} TB; "
                      "dan is een tweede machine nodig.")}


def onderscheidend_vermogen(eigen: dict, ander: dict, *, producties_per_jaar: int) -> dict:
    """248 — Waarin deze werkwijze verschilt van een andere, in tijd en geld.

    `eigen` en `ander` hebben elk `naam`, `doorlooptijd_uren` per productie en
    `kosten_per_productie`. De functie rekent het verschil per productie én over
    een heel jaar uit, zodat het voordeel een getal is en geen slogan. De invoer
    komt van de aanroeper; er wordt geen concurrent verzonnen.
    """
    if producties_per_jaar < 0:
        raise ValueError("Het aantal producties per jaar mag niet negatief zijn.")

    def _lees(bron: dict, sleutel: str) -> float:
        waarde = float(bron.get(sleutel, 0.0))
        if waarde < 0:
            raise ValueError(f"'{sleutel}' mag niet negatief zijn.")
        return waarde

    eigen_uren, ander_uren = _lees(eigen, "doorlooptijd_uren"), _lees(ander, "doorlooptijd_uren")
    eigen_kosten = _lees(eigen, "kosten_per_productie")
    ander_kosten = _lees(ander, "kosten_per_productie")
    uren_verschil = round(ander_uren - eigen_uren, 2)
    kosten_verschil = round(ander_kosten - eigen_kosten, 2)
    return {
        "eigen": eigen.get("naam", "eigen"),
        "ander": ander.get("naam", "ander"),
        "producties_per_jaar": producties_per_jaar,
        "uren_verschil_per_productie": uren_verschil,
        "kosten_verschil_per_productie": kosten_verschil,
        "uren_winst_per_jaar": round(uren_verschil * producties_per_jaar, 2),
        "kosten_winst_per_jaar": round(kosten_verschil * producties_per_jaar, 2),
        "tekst": (f"Per productie {uren_verschil:g} uur en {_euro(kosten_verschil)} verschil; "
                  f"over {producties_per_jaar} producties per jaar {uren_verschil * producties_per_jaar:g} "
                  f"uur en {_euro(kosten_verschil * producties_per_jaar)}."),
    }


def opleidingsplan(modules: list[dict], *, uurtarief: float, uren_per_dag: float = 4.0,
                   start: str | None = None) -> dict:
    """249 — Een opleidingsplan voor nieuwe medewerkers: uren, kosten en dagen.

    Elke module heeft `naam` en `uren`. De functie telt de uren, rekent de kosten
    met het door de aanroeper opgegeven uurtarief en verdeelt de modules over dagen
    van `uren_per_dag`, zodat er een echte planning uitkomt. `start` is de eerste
    dag (jjjj-mm-dd) en is optioneel.
    """
    if uurtarief < 0:
        raise ValueError("Het uurtarief mag niet negatief zijn.")
    if uren_per_dag <= 0:
        raise ValueError("Het aantal uren per dag moet groter dan nul zijn.")
    regels, totaal_uren = [], 0.0
    for module in modules:
        uren = float(module.get("uren", 0.0))
        if uren < 0:
            raise ValueError("Het aantal uren mag niet negatief zijn.")
        regels.append({"naam": module.get("naam", "?"), "uren": round(uren, 2)})
        totaal_uren = round(totaal_uren + uren, 2)
    kosten = round(totaal_uren * uurtarief, 2)
    dagen = max(1, math.ceil(totaal_uren / uren_per_dag)) if totaal_uren else 0
    begin = datetime.strptime(start, "%Y-%m-%d").date() if start else None
    planning, dagnummer, gevuld = [], 1, 0.0
    for regel in regels:
        if gevuld and gevuld + regel["uren"] > uren_per_dag:
            dagnummer += 1
            gevuld = 0.0
        datum = (begin + timedelta(days=dagnummer - 1)).isoformat() if begin else None
        planning.append({"module": regel["naam"], "dag": dagnummer, "datum": datum})
        gevuld += regel["uren"]
    return {"regels": regels, "totaal_uren": totaal_uren, "uurtarief": round(uurtarief, 2),
            "kosten": kosten, "uren_per_dag": uren_per_dag, "dagen": dagen,
            "planning": planning,
            "tekst": (f"{totaal_uren:g} uur opleiding in {dagen} dagen van {uren_per_dag:g} uur; "
                      f"kosten {_euro(kosten)} bij {_euro(uurtarief)} per uur.")}


def demonstratiemodus(voorbeeld: dict, *, map_: str | Path) -> dict:
    """250 — Een veilige demo met voorbeeldmateriaal, zonder echte gegevens.

    `voorbeeld` bevat de invoer die de demo gebruikt (`terabytes`, `uren`, `pakket`
    en `klant`). De functie rekent met de echte prijslijst een voorbeeldberekening
    en een voorbeeldofferte uit en schrijft die als demonstratiebestanden weg in de
    map die je aanwijst. Er wordt niets buiten die map aangeraakt en er wordt niets
    uit de administratie gelezen — de demo kan dus geen kwaad.
    """
    map_ = Path(map_)
    if not map_.is_dir():
        raise NotADirectoryError(f"{map_} bestaat niet; de demo schrijft nergens anders.")
    terabytes = float(voorbeeld.get("terabytes", 0.0))
    uren = float(voorbeeld.get("uren", 0.0))
    pakket = voorbeeld.get("pakket") or None
    klant = voorbeeld.get("klant", "Voorbeeldklant")
    berekening = tarieven.bereken_kosten(terabytes=terabytes, uren=uren, pakket=pakket)
    offerteregels = [{"omschrijving": post["omschrijving"], "aantal": post["aantal"],
                      "tarief": post["tarief"]} for post in berekening["posten"]]
    offerte = commercie.offerte(offerteregels, klant=klant)
    rapport = ["DEMONSTRATIE — voorbeeldmateriaal, geen echte productie", "",
              f"Voorbeeld: {terabytes:g} TB, {uren:g} uur" + (f", pakket {pakket}" if pakket else ""),
              f"Berekening exclusief btw: {_euro(berekening['subtotaal'])}",
              f"Btw {berekening['btw_percentage']:g}%: {_euro(berekening['btw'])}",
              f"Totaal inclusief btw: {_euro(berekening['totaal'])}", "",
              "Dit bestand is bedoeld om een klant de werkwijze te laten zien."]
    rapportbestand = map_ / "demo-rapport.txt"
    offertebestand = map_ / "demo-offerte.txt"
    rapportbestand.write_text("\n".join(rapport) + "\n", encoding="utf-8")
    offertebestand.write_text("DEMONSTRATIE\n\n" + offerte["tekst"] + "\n", encoding="utf-8")
    return {"berekening": berekening, "offerte": offerte,
            "bestanden": [str(rapportbestand), str(offertebestand)],
            "totaal": berekening["totaal"],
            "tekst": (f"Demo met {terabytes:g} TB, totaal {_euro(berekening['totaal'])}; "
                      f"twee bestanden geschreven in {map_}.")}


def beschrijf() -> str:
    """Een leesbare tabel met de opties van groep O en hun functie."""
    regels = ["Bedrijfsvoering en dienstverlening (250-boek 236-250)", "",
              f"Btw-percentage uit de prijslijst: {BTW:g}%",
              "Optie 246 (facturatie-overzicht) is al af en zit hier niet in.", ""]
    for nummer, titel, functie in OPTIES:
        regels.append(f"  {nummer}  {titel:<32} {functie}()")
    return "\n".join(regels)


if __name__ == "__main__":
    print(beschrijf())
