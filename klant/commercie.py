"""Commercieel en financieel: groep S van het 500-boek (opties 364-380).

Deze module gaat over de vraag die komt nadat de techniek werkt: *wat kost het,
wat levert het op, en hoe verkoop ik het?* Elk van de vijftien opties is een
echte berekening en niet een tabel met alleen tekst.

Wat er in zit:

* **Verdienmodellen** (364-366): een abonnement, een licentie per jaar en een
  eenmalige licentie over dezelfde jaren naast elkaar, met het jaar waarin de
  eenmalige aankoop de goedkoopste wordt (het omslagpunt).
* **Kennismaken en afspraken** (367-370): een proefperiode die echt een einddatum
  rekent, een servicecontract met indexatie, serviceafspraken met een reactietijd
  erbij, en meerwerk boven de inbegrepen uren.
* **Prijskaartjes** (372-374): kosten per terabyte, een tarief per upload en een
  prijs per draaidag — alle drie als echte doorrekening.
* **Korting en papierwerk** (375-376): een staffelkorting die per schijf oploopt,
  en een offerte die de regels en het totaal zelf uitrekent.
* **De cijfers erachter** (378-380): een winstberekening met marge en break-even,
  een groeiplanning over meerdere jaren en een investeringsplan met afschrijving
  en terugverdientijd.

De tarieven en het btw-percentage komen uit `tarieven.py`, zodat er maar één
prijslijst is om te onderhouden. Wat hier staat bouwt daarop voort en doet het
niet opnieuw.
"""
from __future__ import annotations

from datetime import date, datetime, timedelta

from klant import tarieven
#: Het btw-percentage uit de prijslijst, voor offertes en berekeningen.
BTW = tarieven.TARIEVEN["btw_percentage"]

#: Standaardstaffel voor volume-korting: tot en met een bedrag een oplopend
#: percentage. `tot` van `None` betekent: alles daarboven.
STANDAARD_STAFFEL: tuple[dict, ...] = (
    {"tot": 500.0, "korting": 0.0},
    {"tot": 2000.0, "korting": 5.0},
    {"tot": 10000.0, "korting": 10.0},
    {"tot": None, "korting": 15.0},
)

#: De vijftien opties met nummer, titel en de functie die het echte werk doet.
OPTIES: tuple[tuple[int, str, str], ...] = (
    (364, "Abonnement", "abonnement"),
    (365, "Licentie per jaar", "jaarlicentie"),
    (366, "Eenmalige licentie", "eenmalige_licentie"),
    (367, "Proefperiode", "proefperiode"),
    (368, "Servicecontract", "servicecontract"),
    (369, "Serviceafspraken", "serviceafspraken"),
    (370, "Meerwerk", "meerwerk"),
    (372, "Kosten per terabyte", "kosten_per_terabyte"),
    (373, "Tarief per upload", "tarief_per_upload"),
    (374, "Prijs per draaidag", "prijs_per_draaidag"),
    (375, "Korting bij volume", "volume_korting"),
    (376, "Offerte-sjabloon", "offerte"),
    (378, "Winstberekening", "winstberekening"),
    (379, "Groeiplanning", "groeiplanning"),
    (380, "Investeringsplan", "investeringsplan"),
)


def _euro(bedrag: float) -> str:
    """Een bedrag als leesbare euro-tekst met twee decimalen."""
    return f"€ {round(bedrag, 2):.2f}"


# --------------------------------------------------------------------------
# 364-366: verdienmodellen naast elkaar, met het omslagpunt
# --------------------------------------------------------------------------

def abonnement(prijs_per_maand: float, *, jaren: int = 3) -> dict:
    """364 — Wat een abonnement over N jaar kost.

    Een abonnement loopt per maand door; de kosten zijn dus twaalf keer het
    maandbedrag per jaar. De regels laten elk jaar apart zien, zodat te
    vergelijken is met de andere twee modellen.
    """
    if prijs_per_maand < 0:
        raise ValueError("De prijs per maand mag niet negatief zijn.")
    if jaren <= 0:
        raise ValueError("Het aantal jaren moet groter dan nul zijn.")
    per_jaar = round(prijs_per_maand * 12, 2)
    regels = [{"jaar": nummer + 1, "bedrag": per_jaar} for nummer in range(jaren)]
    totaal = round(per_jaar * jaren, 2)
    return {"model": "abonnement", "prijs_per_maand": round(prijs_per_maand, 2),
            "per_jaar": per_jaar, "jaren": jaren, "regels": regels, "totaal": totaal,
            "tekst": (f"Abonnement van {_euro(prijs_per_maand)} per maand is "
                      f"{_euro(per_jaar)} per jaar, {_euro(totaal)} over {jaren} jaar.")}


def jaarlicentie(prijs_per_jaar: float, *, jaren: int = 3) -> dict:
    """365 — Wat een licentie per jaar over N jaar kost.

    Een jaarlicentie betaal je eens per jaar; hij is iets voordeliger dan het
    abonnement maar je legt het bedrag ineens neer.
    """
    if prijs_per_jaar < 0:
        raise ValueError("De licentieprijs per jaar mag niet negatief zijn.")
    if jaren <= 0:
        raise ValueError("Het aantal jaren moet groter dan nul zijn.")
    regels = [{"jaar": nummer + 1, "bedrag": round(prijs_per_jaar, 2)}
              for nummer in range(jaren)]
    totaal = round(prijs_per_jaar * jaren, 2)
    return {"model": "jaarlicentie", "prijs_per_jaar": round(prijs_per_jaar, 2),
            "jaren": jaren, "regels": regels, "totaal": totaal,
            "tekst": (f"Licentie per jaar van {_euro(prijs_per_jaar)} is over "
                      f"{jaren} jaar {_euro(totaal)}.")}


def eenmalige_licentie(prijs_eenmalig: float, *, jaren: int = 3,
                       onderhoud_per_jaar: float = 0.0) -> dict:
    """366 — Wat een eenmalige licentie over N jaar kost.

    Bij een eenmalige licentie betaal je de aankoop een keer en daarna alleen
    het jaarlijkse onderhoud. Het eerste jaar telt de aankoop plus het
    onderhoud; de jaren daarna alleen het onderhoud.
    """
    if prijs_eenmalig < 0 or onderhoud_per_jaar < 0:
        raise ValueError("Bedragen mogen niet negatief zijn.")
    if jaren <= 0:
        raise ValueError("Het aantal jaren moet groter dan nul zijn.")
    regels = []
    for nummer in range(jaren):
        bedrag = round(onderhoud_per_jaar + (prijs_eenmalig if nummer == 0 else 0.0), 2)
        regels.append({"jaar": nummer + 1, "bedrag": bedrag})
    totaal = round(prijs_eenmalig + onderhoud_per_jaar * jaren, 2)
    return {"model": "eenmalige licentie", "prijs_eenmalig": round(prijs_eenmalig, 2),
            "onderhoud_per_jaar": round(onderhoud_per_jaar, 2), "jaren": jaren,
            "regels": regels, "totaal": totaal,
            "tekst": (f"Eenmalig {_euro(prijs_eenmalig)} plus {_euro(onderhoud_per_jaar)} "
                      f"onderhoud per jaar is {_euro(totaal)} over {jaren} jaar.")}


def licentievergelijking(prijs_per_maand: float, prijs_per_jaar: float,
                         prijs_eenmalig: float, *, jaren: int = 5,
                         onderhoud_per_jaar: float = 0.0) -> dict:
    """364-366 — De drie verdienmodellen naast elkaar, met het omslagpunt.

    Het omslagpunt is het aantal jaren waarna de eenmalige licentie goedkoper
    wordt dan het abonnement. Is het abonnement per jaar niet duurder dan het
    onderhoud alleen, dan komt dat omslagpunt er nooit en zegt de functie dat.
    """
    abo = abonnement(prijs_per_maand, jaren=jaren)
    jaar = jaarlicentie(prijs_per_jaar, jaren=jaren)
    eenmalig = eenmalige_licentie(prijs_eenmalig, jaren=jaren,
                                  onderhoud_per_jaar=onderhoud_per_jaar)
    voordeel_per_jaar = round(abo["per_jaar"] - onderhoud_per_jaar, 2)
    if voordeel_per_jaar <= 0:
        omslagpunt = None
        omslag_tekst = ("Het abonnement is per jaar niet duurder dan het onderhoud; "
                        "een omslagpunt komt er niet.")
    else:
        omslagpunt = round(prijs_eenmalig / voordeel_per_jaar, 1)
        omslag_tekst = (f"Na ongeveer {omslagpunt} jaar is de eenmalige licentie "
                        f"goedkoper dan het abonnement.")
    return {"abonnement": abo, "jaarlicentie": jaar, "eenmalige_licentie": eenmalig,
            "jaren": jaren, "omslagpunt": omslagpunt, "omslagpunt_tekst": omslag_tekst,
            "tekst": (f"Over {jaren} jaar: abonnement {_euro(abo['totaal'])}, "
                      f"jaarlicentie {_euro(jaar['totaal'])}, eenmalig "
                      f"{_euro(eenmalig['totaal'])}. {omslag_tekst}")}


# --------------------------------------------------------------------------
# 367-370: kennismaken en afspraken
# --------------------------------------------------------------------------

def proefperiode(start: str, *, dagen: int = 30, nu: date | None = None) -> dict:
    """367 — De proefperiode met een echte einddatum.

    `start` is jjjj-mm-dd. De functie rekent de einddatum uit en hoeveel dagen
    er nog resteren ten opzichte van `nu` (standaard vandaag). Is de proefperiode
    voorbij, dan zegt de tekst dat.
    """
    if dagen <= 0:
        raise ValueError("De proefperiode moet minstens één dag duren.")
    begin = datetime.strptime(start, "%Y-%m-%d").date()
    einde = begin + timedelta(days=dagen)
    vandaag = nu or date.today()
    resterend = (einde - vandaag).days
    verlopen = resterend <= 0
    return {"start": begin.isoformat(), "eind": einde.isoformat(), "dagen": dagen,
            "resterend": resterend, "verlopen": verlopen,
            "tekst": (f"Proefperiode van {dagen} dagen eindigt op {einde.isoformat()}; "
                      + ("verlopen." if verlopen else f"nog {resterend} dagen te gaan."))}


def servicecontract(contract_per_jaar: float, *, jaren: int = 3, startjaar: int | None = None,
                    verhoging_percentage: float = 0.0) -> dict:
    """368 — Een servicecontract met jaarlijkse indexatie.

    Elk jaar wordt het contractbedrag met `verhoging_percentage` opgehoogd ten
    opzichte van het jaar ervoor; het eerste jaar is het kale bedrag. Zo is te
    zien wat een meerjarig contract in totaal kost.
    """
    if contract_per_jaar < 0:
        raise ValueError("Het contractbedrag mag niet negatief zijn.")
    if verhoging_percentage < 0:
        raise ValueError("De verhoging mag niet negatief zijn.")
    if jaren <= 0:
        raise ValueError("Het aantal jaren moet groter dan nul zijn.")
    beginjaar = startjaar if startjaar is not None else date.today().year
    regels, totaal = [], 0.0
    for nummer in range(jaren):
        factor = (1 + verhoging_percentage / 100) ** nummer
        bedrag = round(contract_per_jaar * factor, 2)
        totaal = round(totaal + bedrag, 2)
        regels.append({"jaar": beginjaar + nummer, "bedrag": bedrag})
    return {"contract_per_jaar": round(contract_per_jaar, 2), "jaren": jaren,
            "verhoging_percentage": verhoging_percentage, "regels": regels, "totaal": totaal,
            "tekst": (f"Contract van {_euro(contract_per_jaar)} per jaar"
                      + (f" met {verhoging_percentage:g}% indexatie" if verhoging_percentage else "")
                      + f" kost over {jaren} jaar {_euro(totaal)}.")}


def serviceafspraken(afspraken: list[dict], *, grens_uren: float = 8.0) -> dict:
    """369 — Serviceafspraken met een reactietijd en de bijbehorende kosten.

    Elke afspraak heeft `naam`, `reactietijd_uren`, `uren` en `tarief`. De functie
    rekent het bedrag per afspraak uit, telt het op en noemt welke afspraken
    buiten de afgesproken reactietijd vallen.
    """
    regels = []
    for afspraak in afspraken:
        uren = float(afspraak.get("uren", 0.0))
        tarief = float(afspraak.get("tarief", 0.0))
        reactietijd = float(afspraak.get("reactietijd_uren", 0.0))
        regels.append({"naam": afspraak.get("naam", "?"), "reactietijd_uren": reactietijd,
                       "uren": round(uren, 2), "tarief": round(tarief, 2),
                       "bedrag": round(uren * tarief, 2),
                       "binnen_grens": reactietijd <= grens_uren})
    totaal = round(sum(regel["bedrag"] for regel in regels), 2)
    te_laat = [regel["naam"] for regel in regels if not regel["binnen_grens"]]
    gemiddelde = round(sum(regel["reactietijd_uren"] for regel in regels) / len(regels), 2) \
        if regels else 0.0
    return {"regels": regels, "totaal": totaal, "grens_uren": grens_uren,
            "gemiddelde_reactietijd": gemiddelde, "te_laat": te_laat,
            "tekst": (f"{len(regels)} afspraken voor {_euro(totaal)}; gemiddelde reactietijd "
                      f"{gemiddelde:g} uur — " +
                      ("alles binnen de grens." if not te_laat else
                       "te laat: " + ", ".join(te_laat) + "."))}


def meerwerk(posten: list[dict], *, uurloon: float, inbegrepen_uren: float = 0.0) -> dict:
    """370 — Meerwerk: alles boven de inbegrepen uren wordt apart gerekend.

    Elke post heeft `naam` en `uren`. De eerste `inbegrepen_uren` uren zitten in
    het pakket; alleen de uren daarboven worden gefactureerd.
    """
    if uurloon < 0 or inbegrepen_uren < 0:
        raise ValueError("Uurloon en inbegrepen uren mogen niet negatief zijn.")
    regels = [{"naam": post.get("naam", "?"), "uren": round(float(post.get("uren", 0.0)), 2)}
              for post in posten]
    totaal_uren = round(sum(regel["uren"] for regel in regels), 2)
    gefactureerd_uren = round(max(totaal_uren - inbegrepen_uren, 0.0), 2)
    totaal_bedrag = round(totaal_uren * uurloon, 2)
    gefactureerd_bedrag = round(gefactureerd_uren * uurloon, 2)
    return {"regels": regels, "totaal_uren": totaal_uren, "inbegrepen_uren": inbegrepen_uren,
            "gefactureerd_uren": gefactureerd_uren, "uurloon": round(uurloon, 2),
            "totaal_bedrag": totaal_bedrag, "gefactureerd_bedrag": gefactureerd_bedrag,
            "tekst": (f"{totaal_uren:g} uur waarvan {gefactureerd_uren:g} boven de inbegrepen "
                      f"{inbegrepen_uren:g} uur; meerwerk is {_euro(gefactureerd_bedrag)}.")}


# --------------------------------------------------------------------------
# 372-376: prijskaartjes, korting en papierwerk
# --------------------------------------------------------------------------

def kosten_per_terabyte(terabytes: float, *, tarief_per_tb: float,
                        vaste_kosten: float = 0.0) -> dict:
    """372 — De kosten per terabyte, inclusief de vaste kosten.

    Naast het variabele deel (terabytes maal het tarief) wordt ook uitgerekend
    wat vaste kosten per terabyte doen: bij veel terabytes drukken die de prijs
    per terabyte, bij weinig wegen ze zwaar.
    """
    if terabytes <= 0:
        raise ValueError("Het aantal terabytes moet groter dan nul zijn.")
    if tarief_per_tb < 0 or vaste_kosten < 0:
        raise ValueError("Tarief en vaste kosten mogen niet negatief zijn.")
    variabel = round(terabytes * tarief_per_tb, 2)
    totaal = round(variabel + vaste_kosten, 2)
    per_tb = round(totaal / terabytes, 2)
    zonder_vaste = round(tarief_per_tb, 2)
    return {"terabytes": round(terabytes, 3), "tarief_per_tb": round(tarief_per_tb, 2),
            "vaste_kosten": round(vaste_kosten, 2), "variabel": variabel, "totaal": totaal,
            "per_terabyte": per_tb, "per_terabyte_zonder_vaste": zonder_vaste,
            "tekst": (f"{terabytes:g} TB voor {_euro(per_tb)} per TB (totaal {_euro(totaal)}); "
                      f"zonder vaste kosten is dat {_euro(zonder_vaste)} per TB.")}


def tarief_per_upload(prijs_per_upload: float, aantal: int, *,
                      korting_percentage: float = 0.0) -> dict:
    """373 — Wat een reeks uploads kost, met eventuele korting.

    Het subtotaal is het aantal uploads maal de prijs; daar gaat een korting af
    en zo blijft er een effectieve prijs per upload over.
    """
    if prijs_per_upload < 0:
        raise ValueError("De prijs per upload mag niet negatief zijn.")
    if aantal < 0:
        raise ValueError("Het aantal uploads mag niet negatief zijn.")
    if not 0 <= korting_percentage < 100:
        raise ValueError("De korting moet tussen 0 en 100 procent liggen.")
    subtotaal = round(prijs_per_upload * aantal, 2)
    korting = round(subtotaal * korting_percentage / 100, 2)
    totaal = round(subtotaal - korting, 2)
    per_upload = round(totaal / aantal, 2) if aantal else 0.0
    return {"prijs_per_upload": round(prijs_per_upload, 2), "aantal": aantal,
            "korting_percentage": korting_percentage, "subtotaal": subtotaal,
            "korting": korting, "totaal": totaal, "per_upload": per_upload,
            "tekst": (f"{aantal} uploads van {_euro(prijs_per_upload)} is {_euro(subtotaal)}"
                      + (f", na {korting_percentage:g}% korting {_euro(totaal)}" if korting else "")
                      + f" ({_euro(per_upload)} per upload).")}


def prijs_per_draaidag(dagtarief: float, dagen: int, *, opslag_per_dag: float = 0.0) -> dict:
    """374 — De prijs voor een aantal draaidagen, met een opslag per dag erbij.

    De opslag kan bijvoorbeeld vervoer of weekendtoeslag zijn. Het totaal is het
    aantal dagen maal de dagprijs inclusief opslag.
    """
    if dagtarief < 0 or opslag_per_dag < 0:
        raise ValueError("Dagtarief en opslag mogen niet negatief zijn.")
    if dagen < 0:
        raise ValueError("Het aantal dagen mag niet negatief zijn.")
    per_dag = round(dagtarief + opslag_per_dag, 2)
    totaal = round(per_dag * dagen, 2)
    return {"dagtarief": round(dagtarief, 2), "opslag_per_dag": round(opslag_per_dag, 2),
            "dagen": dagen, "per_dag": per_dag, "totaal": totaal,
            "tekst": (f"{dagen} draaidagen van {_euro(per_dag)} per dag (inclusief "
                      f"{_euro(opslag_per_dag)} opslag) is {_euro(totaal)}.")}


def volume_korting(hoeveelheid: float, *, staffel: tuple[dict, ...] | None = None) -> dict:
    """375 — Staffelkorting die per schijf oploopt.

    Elke schijf van de staffel heeft een bovengrens (`tot`; `None` is alles
    daarboven) en een kortingspercentage. Alleen het deel van de hoeveelheid dat
    binnen die schijf valt, krijgt dat percentage. Zo loopt de korting op
    naarmate de hoeveelheid groter wordt.
    """
    if hoeveelheid < 0:
        raise ValueError("De hoeveelheid mag niet negatief zijn.")
    schijven = staffel or STANDAARD_STAFFEL
    laag = 0.0
    regels, totaal = [], 0.0
    for schijf in schijven:
        tot = schijf.get("tot")
        boven = hoeveelheid if tot is None else min(hoeveelheid, float(tot))
        deel = round(max(boven - laag, 0.0), 2)
        korting = round(deel * float(schijf.get("korting", 0.0)) / 100, 2)
        regels.append({"van": round(laag, 2), "tot": (None if tot is None else round(float(tot), 2)),
                       "korting_percentage": float(schijf.get("korting", 0.0)),
                       "deel": deel, "korting": korting})
        totaal = round(totaal + korting, 2)
        laag = boven
        if boven >= hoeveelheid:
            break
    effectief = round(totaal / hoeveelheid * 100, 2) if hoeveelheid else 0.0
    return {"hoeveelheid": round(hoeveelheid, 2), "regels": regels, "totaal_korting": totaal,
            "effectief_percentage": effectief,
            "tekst": (f"Bij {_euro(hoeveelheid)} aan volume is de korting {_euro(totaal)} "
                      f"({effectief:g}% effectief).")}


def offerte(regels: list[dict], *, btw_percentage: float | None = None,
            korting_percentage: float = 0.0, klant: str = "") -> dict:
    """376 — Een offerte als tekst met regels en een totaal.

    Elke regel heeft `omschrijving`, `aantal` en `tarief`. De functie rekt de
    bedragen per regel uit, telt op, trekt de korting eraf, telt de btw erbij en
    levert de offerte als leesbare tekst op — klaar om te versturen.
    """
    if not 0 <= korting_percentage < 100:
        raise ValueError("De korting moet tussen 0 en 100 procent liggen.")
    btw = BTW if btw_percentage is None else btw_percentage
    uit_regels = []
    for regel in regels:
        aantal = float(regel.get("aantal", 0.0))
        tarief = float(regel.get("tarief", 0.0))
        uit_regels.append({"omschrijving": regel.get("omschrijving", "?"),
                           "aantal": round(aantal, 3), "tarief": round(tarief, 2),
                           "bedrag": round(aantal * tarief, 2)})
    subtotaal = round(sum(regel["bedrag"] for regel in uit_regels), 2)
    korting = round(subtotaal * korting_percentage / 100, 2)
    na_korting = round(subtotaal - korting, 2)
    btw_bedrag = round(na_korting * btw / 100, 2)
    totaal = round(na_korting + btw_bedrag, 2)
    tekstregels = ["Offerte" + (f" voor {klant}" if klant else ""), ""]
    for regel in uit_regels:
        tekstregels.append(f"  {regel['omschrijving']}: {regel['aantal']:g} × "
                           f"{_euro(regel['tarief'])} = {_euro(regel['bedrag'])}")
    tekstregels.append("")
    tekstregels.append(f"Subtotaal: {_euro(subtotaal)}")
    if korting:
        tekstregels.append(f"Korting {korting_percentage:g}%: -{_euro(korting)}")
    tekstregels.append(f"Btw {btw:g}%: {_euro(btw_bedrag)}")
    tekstregels.append(f"Totaal: {_euro(totaal)}")
    return {"regels": uit_regels, "subtotaal": subtotaal, "korting": korting,
            "korting_percentage": korting_percentage, "btw_percentage": btw,
            "btw": btw_bedrag, "totaal": totaal, "tekst": "\n".join(tekstregels)}


# --------------------------------------------------------------------------
# 378-380: de cijfers erachter
# --------------------------------------------------------------------------

def winstberekening(opbrengst: float, kosten: float | None = None, *,
                    kostenposten: list[dict] | None = None) -> dict:
    """378 — Winst uit opbrengst en kosten, met de marge en het break-even.

    De kosten mogen los als een bedrag of als een lijst posten worden gegeven.
    De marge is de winst als percentage van de opbrengst; het break-evenpunt is
    de opbrengst waarbij er precies niets overblijft.
    """
    if kostenposten is not None:
        regels = [{"naam": post.get("naam", "?"), "bedrag": round(float(post.get("bedrag", 0.0)), 2)}
                  for post in kostenposten]
        kosten = round(sum(regel["bedrag"] for regel in regels), 2)
    else:
        regels = []
        kosten = round(float(kosten or 0.0), 2)
    if opbrengst < 0 or kosten < 0:
        raise ValueError("Opbrengst en kosten mogen niet negatief zijn.")
    winst = round(opbrengst - kosten, 2)
    marge = round(winst / opbrengst * 100, 2) if opbrengst else 0.0
    break_even = round(kosten, 2)
    return {"opbrengst": round(opbrengst, 2), "kosten": kosten, "kostenposten": regels,
            "winst": winst, "marge_percentage": marge, "break_even": break_even,
            "tekst": (f"Opbrengst {_euro(opbrengst)} min kosten {_euro(kosten)} is "
                      f"{_euro(winst)} winst ({marge:g}% marge); break-even bij "
                      f"{_euro(break_even)}.")}


def groeiplanning(start_omzet: float, groei_percentage: float, *, jaren: int = 5,
                  startjaar: int | None = None) -> dict:
    """379 — Een meerjarenplan waarin de omzet met een vast percentage groeit.

    Elk jaar groeit de omzet ten opzichte van het jaar ervoor; zo is te zien
    waar je uitkomt en wat het totaal over de hele periode is.
    """
    if start_omzet < 0:
        raise ValueError("De startomzet mag niet negatief zijn.")
    if groei_percentage < 0:
        raise ValueError("Het groeipercentage mag niet negatief zijn.")
    if jaren <= 0:
        raise ValueError("Het aantal jaren moet groter dan nul zijn.")
    beginjaar = startjaar if startjaar is not None else date.today().year
    regels, totaal = [], 0.0
    for nummer in range(jaren):
        omzet = round(start_omzet * (1 + groei_percentage / 100) ** nummer, 2)
        totaal = round(totaal + omzet, 2)
        regels.append({"jaar": beginjaar + nummer, "omzet": omzet})
    eind = regels[-1]["omzet"]
    return {"start_omzet": round(start_omzet, 2), "groei_percentage": groei_percentage,
            "jaren": jaren, "regels": regels, "totaal": totaal, "eind_omzet": eind,
            "tekst": (f"Van {_euro(start_omzet)} met {groei_percentage:g}% per jaar groeit de "
                      f"omzet naar {_euro(eind)} in jaar {jaren}; samen {_euro(totaal)}.")}


def investeringsplan(investeringen: list[dict], *, jaarlijkse_opbrengst: float,
                     jaren: int = 5, startjaar: int | None = None) -> dict:
    """380 — Een investeringsplan met afschrijving en terugverdientijd.

    Elke investering heeft `naam` en `bedrag`. De functie telt ze op, schrijft ze
    lineair af over `jaren` en rekent met de jaarlijkse opbrengst uit na hoeveel
    jaar de investering is terugverdiend.
    """
    if jaarlijkse_opbrengst <= 0:
        raise ValueError("De jaarlijkse opbrengst moet groter dan nul zijn om terug te verdienen.")
    if jaren <= 0:
        raise ValueError("Het aantal jaren moet groter dan nul zijn.")
    beginjaar = startjaar if startjaar is not None else date.today().year
    posten = [{"naam": post.get("naam", "?"), "bedrag": round(float(post.get("bedrag", 0.0)), 2)}
              for post in investeringen]
    totaal = round(sum(post["bedrag"] for post in posten), 2)
    per_jaar = round(totaal / jaren, 2)
    terugverdientijd = round(totaal / jaarlijkse_opbrengst, 2)
    regels, boekwaarde, cumulatief = [], totaal, 0.0
    for nummer in range(jaren):
        afschrijving = round(per_jaar, 2) if nummer < jaren - 1 else round(boekwaarde, 2)
        boekwaarde = round(boekwaarde - afschrijving, 2)
        cumulatief = round(cumulatief + jaarlijkse_opbrengst, 2)
        regels.append({"jaar": beginjaar + nummer, "afschrijving": afschrijving,
                       "boekwaarde": boekwaarde, "cumulatieve_opbrengst": cumulatief})
    return {"posten": posten, "totaal": totaal, "jaren": jaren, "per_jaar_afschrijving": per_jaar,
            "jaarlijkse_opbrengst": round(jaarlijkse_opbrengst, 2),
            "terugverdientijd_jaren": terugverdientijd, "regels": regels,
            "tekst": (f"Investering van {_euro(totaal)} tegen {_euro(jaarlijkse_opbrengst)} per "
                      f"jaar is terugverdiend in {terugverdientijd:g} jaar; afschrijving "
                      f"{_euro(per_jaar)} per jaar.")}


def beschrijf() -> str:
    """Een leesbare tabel met de vijftien opties en hun functie."""
    regels = ["Commercieel en financieel (500-boek 364-380)", "",
              f"Btw-percentage uit de prijslijst: {BTW:g}%", ""]
    for nummer, titel, functie in OPTIES:
        regels.append(f"  {nummer}  {titel:<24} {functie}()")
    return "\n".join(regels)


if __name__ == "__main__":
    print(beschrijf())
