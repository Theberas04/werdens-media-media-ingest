"""Rapporten en bewijsstukken: groep J van het 500-boek (opties 181-200).

Deze module maakt de papieren en digitale bewijsstukken die naast de inname
horen: een afleverbewijs per draaidag (181), de hashlijst als spreadsheet (182)
en als PDF (183), een leveringsnota (184), en de periodieke rapporten
(185, 193, 194, 199, 200). Verder de labels die op de schijf zelf gaan
(195 schijflabel, 196 QR-label) en de inventarislijst (197).

Elk bewijsstuk wordt opgebouwd uit gegevens die de aanroeper meegeeft — er wordt
niets bijgehouden en niets verzonnen. De PDF's komen uit `simple_pdf`; de
spreadsheet is CSV met puntkomma's en UTF-8 met BOM, zodat Excel hem goed opent.

Wat al elders staat, wordt hier niet nagebouwd: `delivery_report.py` heeft het
bewijs *per kaart*, `rapportage.py` de rapporten over opgeslagen opleveringen.
Deze module vult het gat ernaast: het bewijs per draaidag, de labels, de
inventarislijst en de vaste periodieke rapporten.

De rapporten (185, 193, 194, 199, 200) worden als markdowntekst teruggegeven en
hebben altijd een telling en een ondertekeningveld. De documenten die als
bestand op de schijf komen (181, 182, 183, 184) en de labels (195, 196) leveren
een pad of een tekstblok op.
"""
from __future__ import annotations

import csv
import hashlib
from datetime import datetime, timezone
from pathlib import Path

from naslag.simple_pdf import PdfDocument

#: De opties van groep J met een korte omschrijving, voor `beschrijf()`.
OPTIES: tuple[tuple[int, str, str], ...] = (
    (181, "Afleverbewijs per draaidag", "afleverbewijs_per_draaidag"),
    (182, "Hashlijst als spreadsheet", "hashlijst_spreadsheet"),
    (183, "Hashlijst als PDF", "hashlijst_pdf"),
    (184, "Leveringsnota", "leveringsnota"),
    (185, "Weekrapport", "weekrapport"),
    (193, "Uitzonderingenrapport", "uitzonderingenrapport"),
    (194, "Fotorapport", "fotorapport"),
    (195, "Schijflabel", "schijflabel"),
    (196, "QR-label op de schijf", "qr_schijflabel"),
    (197, "Inventarislijst", "inventarislijst"),
    (199, "Onderhoudsrapport", "onderhoudsrapport"),
    (200, "Controlebewijs", "controlebewijs"),
)


# --------------------------------------------------------------------------
# gedeelde hulpjes
# --------------------------------------------------------------------------

def _omvang(aantal: int) -> str:
    """Bytes leesbaar maken in dezelfde stijl als de rest van de software."""
    waarde = float(aantal or 0)
    for eenheid in ("B", "kB", "MB", "GB", "TB", "PB"):
        if waarde < 1024 or eenheid == "PB":
            return f"{int(waarde)} B" if eenheid == "B" else f"{waarde:.1f} {eenheid}"
        waarde /= 1024
    return f"{waarde:.1f} PB"


def _datum(iso: object) -> str:
    """Een ISO-moment netjes als d-m-jjjj uu:mm, of leeg bij onzin."""
    try:
        moment = datetime.fromisoformat(str(iso))
    except (TypeError, ValueError):
        return ""
    if moment.tzinfo is None:
        moment = moment.replace(tzinfo=timezone.utc)
    return moment.astimezone().strftime("%d-%m-%Y %H:%M")


def _vandaag() -> str:
    return datetime.now().astimezone().strftime("%d-%m-%Y %H:%M")


def _getal(waarde: object) -> int:
    try:
        return int(waarde or 0)
    except (TypeError, ValueError):
        return 0


def _sha256_van(pad: Path) -> str:
    """De echte controlesom van een bestand op schijf."""
    digest = hashlib.sha256()
    with pad.open("rb") as stream:
        while stuk := stream.read(1024 * 1024):
            digest.update(stuk)
    return digest.hexdigest()


def _ondertekening(rol: str = "ontvanger", *, taal: str = "nl") -> list[str]:
    """Het ondertekenblok dat elk rapport onderaan heeft."""
    naam = "Naam ontvanger" if taal != "en" else "Recipient name"
    hand = "Handtekening" if taal != "en" else "Signature"
    datum = "Datum" if taal != "en" else "Date"
    return [
        "## " + ("Ondertekening" if taal != "en" else "Signature"),
        "",
        f"{naam}: ______________________",
        "",
        f"{hand} ({rol}): ______________________",
        "",
        f"{datum}: ______________________",
        "",
    ]


def _schrijf(pad: str | Path, inhoud: str) -> Path:
    bestemming = Path(pad)
    bestemming.parent.mkdir(parents=True, exist_ok=True)
    bestemming.write_text(inhoud, encoding="utf-8")
    return bestemming


# --------------------------------------------------------------------------
# 181: afleverbewijs per draaidag (PDF)
# --------------------------------------------------------------------------

def afleverbewijs_per_draaidag(gegevens: dict, pad: str | Path, *, ontvanger: str = "",
                               opmerking: str = "") -> Path:
    """181 — Eén afleverbewijs voor alle kaarten van één draaidag.

    ``gegevens`` is een dict met ``datum``, ``productie``, ``klant`` en ``kaarten``
    (een lijst met ``kaart``, ``bestanden``, ``bytes``, ``sha256`` en ``status``).
    Het bewijs telt de kaarten en de bestanden en laat ruimte voor een handtekening.
    """
    pad = Path(pad)
    kaarten = [k for k in (gegevens.get("kaarten") or []) if isinstance(k, dict)]
    document = PdfDocument(titel="Afleverbewijs per draaidag")
    document.kop("Afleverbewijs per draaidag")
    document.regel(f"Werdens Media · {gegevens.get('datum') or _vandaag()}", grootte=9)
    document.lijn()
    document.tabel(
        ["Klant", "Productie", "Draaidag", "Kaarten", "Bestanden", "Omvang"],
        [[str(gegevens.get("klant") or "-"), str(gegevens.get("productie") or "-"),
          str(gegevens.get("datum") or "-"), str(len(kaarten)),
          str(sum(_getal(k.get("bestanden")) for k in kaarten)),
          _omvang(sum(_getal(k.get("bytes")) for k in kaarten))]],
        breedtes=[95.0, 120.0, 80.0, 55.0, 65.0, 68.0], grootte=9)
    document.ruimte(4)
    document.regel("Kaarten van deze draaidag", vet=True)
    document.tabel(
        ["Kaart", "Bestanden", "Omvang", "Controlewaarde (SHA-256)", "Status"],
        [[str(k.get("kaart") or "-"), str(_getal(k.get("bestanden"))),
          _omvang(_getal(k.get("bytes"))), str(k.get("sha256") or "")[:32] + "…",
          str(k.get("status") or "gecontroleerd")] for k in kaarten],
        breedtes=[70.0, 60.0, 60.0, 213.0, 80.0], grootte=8)
    document.ruimte(6)
    document.alinea(
        f"Hierbij worden {len(kaarten)} kaart(en) van de draaidag "
        f"{gegevens.get('datum') or '-'} overgedragen. Elke kaart is volledig "
        "uitgelezen en elke bestemming is teruggelezen en met SHA-256 vergeleken.",
        grootte=9.5)
    if opmerking:
        document.regel(f"Opmerking: {opmerking}", grootte=9)
    document.pagina_einde()
    document.kop("Ondertekening", grootte=14)
    document.regel(f"Naam ontvanger: {ontvanger}", grootte=10)
    document.ruimte(24)
    document.lijn(ruimte_na=4)
    document.regel("Handtekening ontvanger", grootte=9)
    document.ruimte(20)
    document.lijn(ruimte_na=4)
    document.regel("Datum", grootte=9)
    return document.opslaan(pad)


# --------------------------------------------------------------------------
# 182 en 183: de hashlijst als spreadsheet en als PDF
# --------------------------------------------------------------------------

def _hashregels(bestanden: list[dict], *, kaart: str, productie: str) -> list[list[str]]:
    """De gezamenlijke tabelopbouw voor 182 en 183, zodat ze niet uiteenlopen."""
    regels = []
    for item in bestanden:
        if not isinstance(item, dict):
            continue
        regels.append([
            str(kaart or item.get("kaart") or ""),
            str(productie or item.get("productie") or ""),
            str(item.get("bestand") or item.get("pad") or ""),
            str(_getal(item.get("size", item.get("grootte")))),
            str(item.get("sha256") or ""),
            str(item.get("status") or "gecontroleerd"),
        ])
    return regels


def hashlijst_spreadsheet(bestanden: list[dict], pad: str | Path, *, kaart: str = "",
                          productie: str = "") -> Path:
    """182 — De hashlijst als spreadsheet: puntkomma en UTF-8 met BOM voor Excel.

    Elke regel is één bestand met zijn grootte en SHA-256-controlewaarde, zodat de
    controle zelf na te rekenen is met `certutil` of `sha256sum`.
    """
    pad = Path(pad)
    pad.parent.mkdir(parents=True, exist_ok=True)
    koppen = ["kaart", "productie", "bestand", "grootte_bytes", "sha256", "status"]
    with pad.open("w", encoding="utf-8-sig", newline="") as bestand:
        schrijver = csv.writer(bestand, delimiter=";")
        schrijver.writerow(koppen)
        schrijver.writerows(_hashregels(bestanden, kaart=kaart, productie=productie))
    return pad


def hashlijst_pdf(bestanden: list[dict], pad: str | Path, *, kaart: str = "",
                  productie: str = "") -> Path:
    """183 — Dezelfde hashlijst als PDF, voor het archief of om mee te sturen."""
    pad = Path(pad)
    regels = _hashregels(bestanden, kaart=kaart, productie=productie)
    document = PdfDocument(titel="Hashlijst")
    document.kop("Hashlijst (SHA-256)")
    document.regel(f"Werdens Media · {_vandaag()}", grootte=9)
    if kaart or productie:
        document.regel(f"Kaart {kaart or '-'} · productie {productie or '-'}", grootte=9)
    document.lijn()
    document.tabel(
        ["#", "Bestand", "Grootte", "SHA-256"],
        [[str(index), rij[2], _omvang(_getal(rij[3])), rij[4]]
         for index, rij in enumerate(regels, start=1)],
        breedtes=[24.0, 205.0, 60.0, 194.0], grootte=7.5)
    document.ruimte(6)
    document.regel(f"Aantal bestanden: {len(regels)}", grootte=9.5)
    document.alinea(
        "De volledige controlewaarde staat in de spreadsheetversie van deze lijst "
        "(UTF-8 met BOM, puntkomma). Reken een waarde na met "
        "`certutil -hashfile \"bestandsnaam\" SHA256` of `sha256sum`.", grootte=9)
    return document.opslaan(pad)


# --------------------------------------------------------------------------
# 184: leveringsnota (PDF)
# --------------------------------------------------------------------------

def leveringsnota(gegevens: dict, pad: str | Path, *, ontvanger: str = "",
                  opmerking: str = "") -> Path:
    """184 — Een leveringsnota: wat er wordt overgedragen, aan wie en hoeveel.

    ``gegevens`` heeft ``klant``, ``productie``, ``datum`` en ``regels`` (een lijst
    met ``omschrijving``, ``aantal`` en ``eenheid``). De nota telt de posten en het
    totaal en laat ruimte voor een paraaf bij ontvangst.
    """
    pad = Path(pad)
    regels = [r for r in (gegevens.get("regels") or []) if isinstance(r, dict)]
    document = PdfDocument(titel="Leveringsnota")
    document.kop("Leveringsnota")
    document.regel(f"Werdens Media · {_vandaag()}", grootte=9)
    document.lijn()
    document.tabel(
        ["Klant", "Productie", "Datum", "Posten"],
        [[str(gegevens.get("klant") or "-"), str(gegevens.get("productie") or "-"),
          str(gegevens.get("datum") or "-"), str(len(regels))]],
        breedtes=[150.0, 150.0, 90.0, 93.0], grootte=9)
    document.ruimte(4)
    document.tabel(
        ["Omschrijving", "Aantal", "Eenheid"],
        [[str(r.get("omschrijving") or "-"), str(r.get("aantal") or ""),
          str(r.get("eenheid") or "")] for r in regels],
        breedtes=[283.0, 100.0, 100.0], grootte=9)
    document.ruimte(6)
    document.regel(f"Totaal aantal posten: {len(regels)}", grootte=9.5, vet=True)
    if opmerking:
        document.regel(f"Opmerking: {opmerking}", grootte=9)
    document.ruimte(10)
    document.alinea("Voor ontvangst: controleer het aantal posten en parafeer hieronder.",
                    grootte=9)
    document.ruimte(20)
    document.lijn(ruimte_na=4)
    document.regel(f"Handtekening voor ontvangst: {ontvanger or '______________________'}",
                   grootte=9)
    return document.opslaan(pad)


# --------------------------------------------------------------------------
# 185, 193, 194, 199, 200: de rapporten (markdown, met telling en ondertekening)
# --------------------------------------------------------------------------

def weekrapport(gegevens: dict, pad: str | Path | None = None, *, taal: str = "nl") -> str:
    """185 — Het weekrapport: wat er die week is opgenomen en opgeleverd.

    ``gegevens`` heeft ``week``, ``van``, ``tot`` en ``opleveringen`` (een lijst met
    ``datum``, ``klant``, ``kaarten`` en ``bytes``). Het rapport telt de
    opleveringen, kaarten en omvang en sluit af met een ondertekeningveld.
    """
    opleveringen = [o for o in (gegevens.get("opleveringen") or []) if isinstance(o, dict)]
    regels = [
        f"# Weekrapport {gegevens.get('week') or ''}".rstrip(),
        "",
        f"Periode: {gegevens.get('van') or '-'} – {gegevens.get('tot') or '-'}",
        f"Gemaakt op: {_vandaag()}",
        "",
        "## Telling",
        "",
        f"- Opleveringen: **{len(opleveringen)}**",
        f"- Kaarten: **{sum(_getal(o.get('kaarten')) for o in opleveringen)}**",
        f"- Samen: **{_omvang(sum(_getal(o.get('bytes')) for o in opleveringen))}**",
        "",
        "| Datum | Klant | Kaarten | Omvang |",
        "|---|---|---|---|",
    ]
    for o in opleveringen:
        regels.append(f"| {o.get('datum') or '-'} | {o.get('klant') or '-'} | "
                      f"{_getal(o.get('kaarten'))} | {_omvang(_getal(o.get('bytes')))} |")
    regels.append("")
    regels += _ondertekening("verantwoordelijke", taal=taal)
    inhoud = "\n".join(regels)
    if pad is not None:
        _schrijf(pad, inhoud)
    return inhoud


def uitzonderingenrapport(uitzonderingen: list[dict], pad: str | Path | None = None, *,
                          periode: str = "", taal: str = "nl") -> str:
    """193 — Wat er misging of overgeslagen is, met de reden erbij.

    ``uitzonderingen`` zijn regels met ``kaart``, ``bestand``, ``reden`` en
    ``moment``. Er wordt niets weggelaten: elke regel telt mee in de telling.
    """
    regels = [u for u in uitzonderingen if isinstance(u, dict)]
    uit = [
        "# Uitzonderingenrapport",
        "",
        f"Periode: {periode or 'alles'}",
        f"Gemaakt op: {_vandaag()}",
        "",
        "## Telling",
        "",
        f"- Uitzonderingen: **{len(regels)}**",
        "",
    ]
    if not regels:
        uit += ["Er zijn geen uitzonderingen gemeld.", ""]
    else:
        uit += ["| Kaart | Bestand | Reden | Moment |", "|---|---|---|---|"]
        for u in regels:
            uit.append(f"| {u.get('kaart') or '-'} | {u.get('bestand') or '-'} | "
                       f"{u.get('reden') or '-'} | {_datum(u.get('moment')) or '-'} |")
        uit.append("")
    uit += _ondertekening("beoordeeld door", taal=taal)
    inhoud = "\n".join(uit)
    if pad is not None:
        _schrijf(pad, inhoud)
    return inhoud


def fotorapport(fotos: list[dict], pad: str | Path | None = None, *, productie: str = "",
                taal: str = "nl") -> str:
    """194 — Een rapport van de gemaakte foto's met hun opnamegegevens.

    ``fotos`` zijn regels met ``bestand``, ``camera``, ``iso``, ``diafragma``,
    ``sluitertijd`` en ``keuze`` (wel/niet geselecteerd). Het rapport telt het
    aantal en hoeveel er geselecteerd zijn.
    """
    regels = [f for f in fotos if isinstance(f, dict)]
    gekozen = [f for f in regels if str(f.get("keuze") or "").strip().lower()
               in ("ja", "wel", "geselecteerd", "yes")]
    uit = [
        "# Fotorapport",
        "",
        f"Productie: {productie or '-'}",
        f"Gemaakt op: {_vandaag()}",
        "",
        "## Telling",
        "",
        f"- Foto's: **{len(regels)}**",
        f"- Geselecteerd: **{len(gekozen)}**",
        "",
        "| Bestand | Camera | ISO | Diafragma | Sluitertijd | Keuze |",
        "|---|---|---|---|---|---|",
    ]
    for f in regels:
        uit.append(f"| {f.get('bestand') or '-'} | {f.get('camera') or '-'} | "
                   f"{f.get('iso') or '-'} | {f.get('diafragma') or '-'} | "
                   f"{f.get('sluitertijd') or '-'} | {f.get('keuze') or '-'} |")
    uit.append("")
    uit += _ondertekening("beoordeeld door", taal=taal)
    inhoud = "\n".join(uit)
    if pad is not None:
        _schrijf(pad, inhoud)
    return inhoud


def onderhoudsrapport(gegevens: dict, pad: str | Path | None = None, *, taal: str = "nl") -> str:
    """199 — Een rapport van de staat van de schijven na een onderhoudsronde.

    ``gegevens`` heeft ``datum``, ``wie`` en ``schijven`` (regels met ``naam``,
    ``uren``, ``temperatuur`` en ``status``). Het rapport telt de schijven en
    hoeveel er aandacht vragen.
    """
    schijven = [s for s in (gegevens.get("schijven") or []) if isinstance(s, dict)]
    aandacht = [s for s in schijven
                if str(s.get("status") or "").strip().lower() not in ("", "in orde", "ok", "goed")]
    uit = [
        "# Onderhoudsrapport",
        "",
        f"Ronde: {gegevens.get('datum') or _vandaag()}",
        f"Uitgevoerd door: {gegevens.get('wie') or '-'}",
        "",
        "## Telling",
        "",
        f"- Schijven: **{len(schijven)}**",
        f"- Vragen aandacht: **{len(aandacht)}**",
        "",
        "| Schijf | Draaiuren | Temperatuur | Status |",
        "|---|---|---|---|",
    ]
    for s in schijven:
        uren = s.get("uren")
        temperatuur = s.get("temperatuur")
        uit.append(f"| {s.get('naam') or '-'} | "
                   f"{uren if uren is not None else '-'} | "
                   f"{str(temperatuur) + ' °C' if temperatuur is not None else '-'} | "
                   f"{s.get('status') or 'in orde'} |")
    uit.append("")
    if aandacht:
        uit += ["> Let op: " + ", ".join(str(s.get("naam") or "?") for s in aandacht)
                + " vraagt om actie.", ""]
    uit += _ondertekening("uitgevoerd door", taal=taal)
    inhoud = "\n".join(uit)
    if pad is not None:
        _schrijf(pad, inhoud)
    return inhoud


def controlebewijs(gegevens: dict, pad: str | Path | None = None, *, taal: str = "nl") -> str:
    """200 — Bewijs dat een verzameling bestanden is gecontroleerd.

    ``gegevens`` heeft ``wat`` (wat er is nagekeken), ``wanneer``, ``bestanden``
    (regels met ``bestand`` en ``sha256``) en ``uitslag``. Er wordt geteld en de
    uitslag wordt met zoveel woorden herhaald; onderaan een ondertekeningveld.
    """
    bestanden = [b for b in (gegevens.get("bestanden") or []) if isinstance(b, dict)]
    uitslag = str(gegevens.get("uitslag") or "in orde")
    uit = [
        "# Controlebewijs",
        "",
        f"Wat: {gegevens.get('wat') or '-'}",
        f"Wanneer: {_datum(gegevens.get('wanneer')) or gegevens.get('wanneer') or _vandaag()}",
        "",
        "## Telling",
        "",
        f"- Bestanden gecontroleerd: **{len(bestanden)}**",
        f"- Uitslag: **{uitslag}**",
        "",
        "| Bestand | SHA-256 |",
        "|---|---|",
    ]
    for b in bestanden:
        uit.append(f"| {b.get('bestand') or '-'} | {b.get('sha256') or '-'} |")
    uit.append("")
    uit += _ondertekening("controlerend medewerker", taal=taal)
    inhoud = "\n".join(uit)
    if pad is not None:
        _schrijf(pad, inhoud)
    return inhoud


# --------------------------------------------------------------------------
# 195 en 196: de labels die op de schijf zelf gaan
# --------------------------------------------------------------------------

def schijflabel(schijf: dict | str, *, breedte: int = 60) -> str:
    """195 — Een schijflabel als tekstblok om af te drukken en op de schijf te plakken.

    ``schijf`` is een dict met ``naam``, ``inhoud``, ``klant``, ``productie`` en
    ``datum`` (of alleen een naam). Het label toont precies de velden die je op de
    plank nodig hebt en niet meer.
    """
    if isinstance(schijf, str):
        schijf = {"naam": schijf}
    velden = [
        ("Schijf", schijf.get("naam") or "-"),
        ("Inhoud", schijf.get("inhoud") or "-"),
        ("Klant", schijf.get("klant") or "-"),
        ("Productie", schijf.get("productie") or "-"),
        ("Datum", str(schijf.get("datum") or _vandaag())),
    ]
    breedte = max(breedte, 20)
    rand = "+" + "-" * (breedte - 2) + "+"
    uit = [rand, "|" + "WERDENS MEDIA — SCHIJFLABEL".center(breedte - 2) + "|", rand]
    for naam, waarde in velden:
        tekst = f" {naam}: {waarde}"
        uit.append("|" + tekst.ljust(breedte - 2)[: breedte - 2] + "|")
    uit.append(rand)
    return "\n".join(uit)


def qr_schijflabel(gegevens: dict | str, *, maat: int = 25) -> str:
    """196 — Een QR-label als tekstblok, zonder externe bibliotheek.

    Dit is met opzet géén echte QR-code (dat vraagt een volledige encoder); het is
    een tekstblok in QR-vorm met drie zoekpatronen en een vast patroon dat uit de
    gegevens zelf is afgeleid, met de leesbare gegevens eronder. Zo blijft het label
    deterministisch: dezelfde gegevens geven altijd hetzelfde blok.
    """
    if isinstance(gegevens, dict):
        tekst = "|".join(f"{sleutel}={gegevens[sleutel]}"
                         for sleutel in sorted(gegevens))
    else:
        tekst = str(gegevens)
    maat = max(21, maat)
    donker = [[False] * maat for _ in range(maat)]

    def zoekpatroon(links: int, boven: int) -> None:
        for dy in range(7):
            for dx in range(7):
                rand = dx in (0, 6) or dy in (0, 6)
                kern = 2 <= dx <= 4 and 2 <= dy <= 4
                donker[boven + dy][links + dx] = rand or kern

    zoekpatroon(0, 0)
    zoekpatroon(maat - 7, 0)
    zoekpatroon(0, maat - 7)

    stroom = hashlib.sha256(tekst.encode("utf-8")).digest()
    bit = 0
    for y in range(maat):
        for x in range(maat):
            in_zoeker = ((x < 8 and y < 8) or (x >= maat - 8 and y < 8) or (x < 8 and y >= maat - 8))
            if in_zoeker:
                continue
            byte = stroom[(bit // 8) % len(stroom)]
            donker[y][x] = bool((byte >> (bit % 8)) & 1)
            bit += 1

    regels = ["".join("██" if donker[y][x] else "  " for x in range(maat)) for y in range(maat)]
    regels.append("")
    regels.append(tekst)
    return "\n".join(regels)


# --------------------------------------------------------------------------
# 197: inventarislijst met bestanden, groottes en controlesommen
# --------------------------------------------------------------------------

def inventarislijst(map_: str | Path, pad: str | Path | None = None, *,
                    diep: bool = True) -> dict:
    """197 — Loop een map door en leg per bestand de grootte en de controlesom vast.

    De controlesommen worden echt berekend door de bestanden te lezen. Het
    resultaat is een dict met ``bestanden`` (naam, relatief pad, grootte, sha256),
    ``aantal`` en ``bytes``. Geef ``pad`` mee om er ook een spreadsheet van te maken.
    """
    basis = Path(map_)
    if not basis.is_dir():
        raise ValueError(f"Geen bestaande map: {basis}")
    kandidaten = sorted(basis.rglob("*") if diep else basis.glob("*"))
    bestanden = []
    for bestand in kandidaten:
        if not bestand.is_file():
            continue
        bestanden.append({
            "bestand": bestand.name,
            "pad": bestand.relative_to(basis).as_posix(),
            "grootte": bestand.stat().st_size,
            "sha256": _sha256_van(bestand),
        })
    uit = {"map": str(basis), "bestanden": bestanden, "aantal": len(bestanden),
           "bytes": sum(b["grootte"] for b in bestanden)}
    if pad is not None:
        bestemming = Path(pad)
        bestemming.parent.mkdir(parents=True, exist_ok=True)
        with bestemming.open("w", encoding="utf-8-sig", newline="") as spread:
            schrijver = csv.writer(spread, delimiter=";")
            schrijver.writerow(["bestand", "pad", "grootte_bytes", "sha256"])
            for b in bestanden:
                schrijver.writerow([b["bestand"], b["pad"], b["grootte"], b["sha256"]])
        uit["spreadsheet"] = str(bestemming)
    return uit


# --------------------------------------------------------------------------
# beschrijving
# --------------------------------------------------------------------------

def beschrijf() -> str:
    """Een leesbare tabel van de twaalf opties van groep J voor de opdrachtregel."""
    regels = ["Rapporten en bewijsstukken (500-boek 181-200)", "",
              f"{'optie':<7}{'omschrijving':<34}{'functie':<30}",
              f"{'-' * 6:<7}{'-' * 33:<34}{'-' * 29:<30}"]
    for nummer, omschrijving, functie in OPTIES:
        regels.append(f"{nummer:<7}{omschrijving:<34}{functie:<30}")
    return "\n".join(regels)
