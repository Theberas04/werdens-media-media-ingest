"""Maakt het document over het meldpunt: hoe een koffer zijn stand naar de studio stuurt.

Het meldpunt is het enige stuk van de software dat over twee netwerken heen werkt: de koffer staat
op de set, de studio staat ergens anders. Dit document legt uit waarom dat zo is gebouwd, wat er
precies over de lijn gaat, hoe je het aansluit en waar de grenzen zitten. Het is bedoeld om naast
Tom op tafel te liggen bij het inrichten, niet als verkoopverhaal.

Elke tabelcel wordt hier door :func:`cel` gecontroleerd op de breedte die hij krijgt: `tabel()` in
`simple_pdf` knipt een cel af op één regel in plaats van af te breken, en dan verdwijnt de uitleg
stil uit het document. Te lange tekst hoort in een alinea te staan.

Het bestand komt in docs/ en gaat mee op de schijf (tools/build_iso_tree.py).
"""
from __future__ import annotations

import sys
from datetime import date
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from naslag.simple_pdf import PdfDocument  # noqa: E402

DOCS = ROOT / "docs"

#: De bestanden die dit document noemt bij naam; een test controleert of ze echt bestaan.
BESTANDEN = [
    "applicatie/koffermeldpunt.py",
    "applicatie/kofferstatus.py",
    "applicatie/statusserver.py",
    "applicatie/dashboard_ui.py",
    "applicatie/app_settings.py",
]

#: De grootte die `tabel()` gebruikt; dezelfde waarde als hier, anders klopt de controle niet.
TABELGROOTTE = 8.5


def cel(tekst: str, breedte: float, *, grootte: float = TABELGROOTTE) -> str:
    """Geef de celtekst terug, maar stop als hij niet in de kolom past.

    `PdfDocument.tabel` knipt een te lange cel af op één regel (met een weglatingsteken) in plaats
    van hem af te breken. Dat is stil verlies van uitleg in een document dat er verder gezond
    uitziet, dus hier wordt het een fout in plaats van een verrassing.
    """
    tekens = max(1, int(breedte / (grootte * 0.5)))
    if len(tekst) > tekens:
        raise SystemExit(f"cel te lang voor {breedte} punten ({len(tekst)} van {tekens} tekens): "
                         f"{tekst!r}")
    return tekst


def maak_meldpunt() -> Path:
    """Schrijf docs/meldpunt.pdf en geef het pad terug."""
    pdf = PdfDocument("Meldpunt")
    pdf.kop("Koffers volgen via het meldpunt")
    pdf.regel(f"Werdens Media · opgesteld {date.today().strftime('%d-%m-%Y')}", grootte=9)

    pdf.kop("Waarom er een meldpunt is", grootte=13)
    pdf.alinea(
        "Een flightcase staat niet stil. Hij verhuist met de productie mee en hangt daar aan het "
        "netwerk van de locatie, niet aan het netwerk van de studio. Een koffer op die plek kan het "
        "dashboard in de studio niet bereiken: dat adres bestaat daar niet. Andersom kan de koffer de "
        "studio in de meeste gevallen wel bereiken, via een VPN, een doorgestuurde poort of een map "
        "die naar de cloud synchroniseert. Daarom draait het om: de koffer stuurt zijn stand naar de "
        "studio toe, en niet de studio naar de koffer.", grootte=10)
    pdf.alinea(
        "Dat meldpunt is een klein programma op het netwerk van de studio. Het neemt de standen aan, "
        "legt ze vast per koffer en laat ze lezen. Er valt niets te bedienen, er is geen "
        "gebruikersnaam nodig en er zit geen database achter: één bericht per koffer, en de laatste "
        "stand wint.", grootte=10)

    pdf.kop("De drie delen", grootte=13)
    pdf.tabel(
        ["Deel", "Waar het draait", "Wat het doet"],
        [["Koffer", "op de set",
          cel("Elke twintig seconden zijn stand naar de studio", 290)],
         ["Meldpunt", "in de studio",
          cel("Neemt de standen aan op poort 8090", 290)],
         ["Dashboard", "in de studio",
          cel("Leest de standen en toont de leeftijd erbij", 290)]],
        breedtes=[80, 110, 290])
    pdf.alinea(
        "De drie delen zitten in dezelfde software. Op de machine in de studio zet je het meldpunt "
        "aan en lees je het scherm Koffers; op een machine die meegaat vul je alleen het meldadres "
        "in. De code staat in applicatie/koffermeldpunt.py (het meldpunt en het versturen), "
        "applicatie/kofferstatus.py (de stand en de hartslag), applicatie/statusserver.py (de "
        "leenpagina op de koffer zelf) en applicatie/dashboard_ui.py (het scherm).", grootte=9.5)

    pdf.kop("Wat een koffer elke twintig seconden verstuurt", grootte=13)
    pdf.alinea(
        "De koffer houdt een hartslag bij. Die schrijft de stand weg zolang het programma openstaat, "
        "ook als er niets gebeurt: juist een koffer die niets doet moet je van een uitgevallen koffer "
        "kunnen onderscheiden. Na elke tik gaat hetzelfde bericht naar het meldpunt. De velden:", grootte=10)
    pdf.tabel(
        ["Veld", "Voorbeeld", "Betekenis"],
        [["machine", "SET-02", cel("Naam van de koffer; zonder naam geweigerd", 275)],
         ["versie", "0.9.36", cel("Versie van de software op die machine", 275)],
         ["tijd", "2026-12-17T09:14Z", cel("Het uur van de koffer zelf", 275)],
         ["activiteit", "innemen", cel("Rust, innemen, controleren, uploaden of fout", 275)],
         ["kaart", "A001", cel("Welke kaart in behandeling is", 275)],
         ["productie", "Serie Zomer", cel("De productie waarvoor wordt ingenomen", 275)],
         ["voortgang", "42 procent", cel("Hoe ver de ingest is, met MB per seconde", 275)],
         ["temperatuur", "51", cel("Temperatuur van de machine in graden", 275)],
         ["bezig_seconden", "380", cel("Hoe lang de huidige handeling al duurt", 275)],
         ["schijven", "SSD-A 62 procent", cel("Vrije ruimte per schijf, met een oordeel", 275)],
         ["waarschuwingen", "temperatuur hoog", cel("Wat er mis dreigt te gaan, in gewone taal", 275)],
         ["laatste_controle", "geslaagd", cel("Uitkomst van de laatste controle of ingest", 275)]],
        breedtes=[95, 110, 275])
    pdf.alinea(
        "Een ingest die klaar is wordt niet op de volgende hartslag gewacht: de uitkomst gaat meteen "
        "mee, zodat een scherm op afstand binnen een seconde ziet dat het klaar is. Het versturen mag "
        "nooit een inname laten mislukken. Lukt het melden niet, dan gaat de ingest gewoon door en "
        "staat de reden in de stand van de koffer zelf.", grootte=10)

    pdf.kop("De weg van een bericht", grootte=13)
    for stap in (
        "1. De koffer schrijft zijn stand naar zijn eigen statusbestand.",
        "2. Meteen daarna stuurt hij hetzelfde bericht als JSON naar het meldadres (POST /meld).",
        "3. Is er een gedeelde sleutel ingesteld, dan gaat die mee in de kop X-Koffer-Sleutel.",
        "4. Het meldpunt controleert de sleutel, de grootte en of er een machinenaam in staat.",
        "5. Het zet er zijn eigen tijdstip van ontvangst bij en bewaart het bericht onder de naam van "
        "de koffer in de bewaarmap.",
        "6. Het dashboard leest die map en toont per koffer een regel met de leeftijd sinds "
        "ontvangst.",
    ):
        pdf.regel(stap, grootte=10, inspring=6)

    pdf.kop("Het meldpunt zelf", grootte=13)
    pdf.alinea(
        "Het meldpunt is een kleine webserver die op poort 8090 staat. Er zijn drie adressen:", grootte=10)
    pdf.tabel(
        ["Adres", "Waarvoor"],
        [["POST /meld", cel("Hier komen de standen van de koffers binnen", 370)],
         ["GET /koffers", cel("Alle standen als JSON, voor een scherm of eigen dashboard", 370)],
         ["GET /", cel("Rustige pagina met alle koffers, ververst elke tien seconden", 370)]],
        breedtes=[110, 370])
    pdf.alinea(
        "Het eigen tijdstip van ontvangst is geen detail. Het uur van een koffer op een vreemd "
        "netwerk kan verkeerd staan, en de klok van de studio is de klok waarnaar je kijkt. Daarom "
        "zegt het scherm hoe lang geleden het meldpunt het bericht aannam, niet hoe lang geleden de "
        "koffer het schreef. Een bericht zonder leesbaar tijdstip is verouderd, nooit net binnen.", grootte=10)
    pdf.alinea(
        "Wat het meldpunt weigert, met de reden erbij: een bericht zonder machinenaam (dan is niet te "
        "zeggen van wie de stand is, en zou het de stand van een andere koffer overschrijven), een "
        "bericht zonder de juiste sleutel als er een sleutel is ingesteld, een bericht dat geen "
        "leesbare JSON is, en een bericht groter dan 256 KB. Een statusbericht hoort klein te zijn.", grootte=10)

    pdf.kop("Wat het dashboard laat zien", grootte=13)
    pdf.alinea(
        "Het scherm Koffers heeft drie blokken. Bovenaan staat deze machine zelf, met knoppen om te "
        "verversen, de schijven te meten, de stand te publiceren en de statusdienst aan of uit te "
        "zetten. Daaronder staat het blok Vanuit de studio (meldpunt): dat leest de bewaarmap van het "
        "meldpunt en toont elke koffer die zich gemeld heeft, met de leeftijd erbij; een koffer die "
        "te lang stil is of waarvan het bestand onleesbaar is staat in de waarschuwingskleur met de "
        "reden erbij. Onderaan staat de lijst met de andere koffers die dit scherm rechtstreeks mag "
        "vragen.", grootte=10)
    pdf.alinea(
        "Ouder dan vijf minuten (300 seconden) heet verouderd en wordt rood getoond. Is er geen tijd "
        "in het bericht te vinden, dan staat er letterlijk dat er geen tijdstip bekend is. Een "
        "onleesbaar statusbestand levert een regel met de fout erbij op, geen stil leeg scherm: "
        "ontbreken is ook een uitkomst.", grootte=10)

    pdf.kop("Koppelen in zeven stappen", grootte=13)
    for stap in (
        "1. Op de machine in de studio: open het scherm Koffers en zet het meldpunt aan. Er staat dan "
        "op welke poort het luistert (standaard 8090). Kies een poort die vrij is; is de poort bezet, "
        "dan zegt het programma dat en start het niet.",
        "2. Vul bij Instellingen, onder Flightcase en meldpunt, de map in waarin het meldpunt de "
        "standen bewaart. Zet die map op een share als een tweede scherm of de telefoon in de studio "
        "moet meekijken; anders gebruikt de machine zijn eigen gegevensmap.",
        "3. Vul een gedeelde sleutel in als je wilt dat alleen eigen koffers kunnen melden. Laat hem "
        "leeg voor een open meldpunt binnen het eigen netwerk.",
        "4. Op de koffer: vul bij Instellingen het meldadres in: het adres van de studiomachine, "
        "bijvoorbeeld 192.168.1.100. Een kaal adres is genoeg; de poort 8090 en /meld worden er zelf "
        "achter gezet. Mag de koffer ook via een ander pad melden, vul dan het volledige adres in.",
        "5. Vul op de koffer dezelfde gedeelde sleutel in. Wijkt die af, dan weigert het meldpunt het "
        "bericht en zegt de koffer waarom.",
        "6. Druk op de koffer op Melden nu. Er hoort binnen een seconde een regel bij te komen in het "
        "blok Vanuit de studio (meldpunt).",
        "7. Controleer het kanaal zelf: open op een willekeurige machine in de studio "
        "http://192.168.1.100:8090/ in een browser. Die pagina toont dezelfde standen en ververst "
        "zichzelf.",
    ):
        pdf.regel(stap, grootte=10, inspring=6)
    pdf.alinea(
        "Hoe de koffer de studio bereikt, maakt voor de software niet uit. Binnen één netwerk is het "
        "gewoon het adres. Over de locatie heen zijn er drie werkende wegen: een VPN tussen de koffer "
        "en de studio (het nette antwoord, het verkeer is dan ook versleuteld), een doorgestuurde "
        "poort naar de studiomachine, of een map die naar de cloud synchroniseert als berichtenkanaal. "
        "Dat laatste is wat Publiceren naar doet: de koffer schrijft zijn stand in een map die de "
        "cloud op gaat, en de studio leest hem daar.", grootte=10)

    pdf.kop("De instellingen op een rij", grootte=13)
    pdf.alinea(
        "Deze velden staan bij Instellingen onder Flightcase en meldpunt. Ze gelden per machine: op "
        "de studiomachine vul je de map en de poort van het meldpunt in, op een koffer het meldadres "
        "en de sleutel.", grootte=10)
    pdf.tabel(
        ["Veld in het scherm", "Sleutel", "Wat je invult"],
        [["Meldadres van het meldpunt in de studio", "koffer_meld_adres",
          cel("Op de koffer: adres van de studio", 190)],
         ["Gedeelde sleutel van het meldpunt", "koffer_meld_sleutel",
          cel("Zelfde woord op koffer en studio", 190)],
         ["Map waarin het meldpunt bewaart", "koffer_meldpunt_pad",
          cel("Waar de standen bewaard worden", 190)],
         ["Poort van het meldpunt", "koffer_meldpunt_poort",
          cel("Standaard 8090", 190)],
         ["Publiceren naar (share of cloudmap)", "koffer_publiceer_doel",
          cel("De weg via een gesynchroniseerde map", 190)],
         ["Poort van de statusdienst", "koffer_poort",
          cel("Standaard 8080, alleen eigen netwerk", 190)],
         ["Andere koffers (naam=adres)", "koffers",
          cel("Koffers die dit scherm mag vragen", 190)]],
        breedtes=[170, 110, 190])

    pdf.kop("Wat je wel en niet moet doen", grootte=13)
    for punt in (
        "• Zet het meldpunt op het interne netwerk, niet open naar het internet. Wat er binnenkomt "
        "gaat over lopende producties, en het lezen van de standen is met opzet vrij: er zit geen "
        "wachtwoord op het scherm. Wil je de studio van buitenaf bereiken, gebruik dan een VPN.",
        "• Gebruik de gedeelde sleutel als je meldpunt op een netwerk staat waar meer mensen komen "
        "dan je koffers. Zet die sleutel niet in een map die naar de cloud synchroniseert.",
        "• Vertrouw op het tijdstip van het meldpunt en niet op het uur van de koffer. De koffer "
        "reist en zijn klok kan verkeerd staan.",
        "• Laat de koffer melden en niet het dashboard trekken: een koffer achter een wisselend "
        "netwerk is niet te vinden, een koffer die meldt vindt de studio altijd.",
        "• Zet de statusdienst op de koffer (poort 8080) aan als je op de set zelf wilt meekijken, "
        "bijvoorbeeld op een telefoon. Die dienst is alleen lezen en alleen binnen dat netwerk.",
    ):
        pdf.regel(punt, grootte=10, inspring=6)

    pdf.kop("Als er geen stand doorkomt", grootte=13)
    for punt in (
        "1. Staat het meldpunt aan? Het scherm Koffers zegt het, met de poort erbij.",
        "2. Is het adres goed? Probeer het op de studiomachine zelf met http://127.0.0.1:8090/ in een "
        "browser. Werkt dat wel en van de koffer niet, dan zit het in de weg ernaartoe en niet in de "
        "software.",
        "3. Staat er een sleutel ingesteld en is hij op beide kanten precies gelijk? Een afwijkende "
        "sleutel levert een weigering op met de reden in het antwoord.",
        "4. Mag het verkeer door de firewall van de studiomachine? Poort 8090 moet open staan voor "
        "het netwerk van de koffer.",
        "5. Heeft de machine die het meldpunt draait schrijfrechten in de bewaarmap, ook als het een "
        "share is? Zonder schrijfrecht komt er geen regel bij.",
        "6. Draait de koffer wel? In het blok Deze koffer staat wat deze machine zelf doet; blijft "
        "dat leeg, dan is er iets met de machine zelf aan de hand en niet met het meldpunt.",
    ):
        pdf.regel(punt, grootte=10, inspring=6)

    pdf.kop("Grenzen van dit meldpunt", grootte=13)
    for punt in (
        "• Geen geschiedenis. Elke koffer heeft één bestand met zijn laatste stand; het meldpunt "
        "onthoudt niet wanneer welke ingest liep. Voor het spoor van een inname zijn er het logboek "
        "en de audittrail.",
        "• Geen versleuteling en geen ondertekening. Het verkeer is gewoon HTTP en het bericht is "
        "niet ondertekend: binnen je eigen netwerk of over een VPN is dat te overzien, op een open "
        "netwerk niet. Wie de sleutel kent kan een stand melden.",
        "• Geen alarm. Het scherm laat rood zien dat een bericht te oud is, maar er wordt niemand "
        "gewaarschuwd. Wil je bericht krijgen als een koffer stilvalt, dan hoort daar een aparte "
        "controle bij.",
        "• Geen wachtwoord op het lezen. Het meldpunt is bedoeld voor het interne netwerk van de "
        "studio; de pagina met alle standen is voor iedereen in dat netwerk te openen.",
        "• Een koffer die uitgezet is, is niet te onderscheiden van een koffer waarvan de stekker "
        "eruit ging: in beide gevallen wordt het bericht ouder en na vijf minuten staat de regel op "
        "verouderd.",
    ):
        pdf.regel(punt, grootte=10, inspring=6)

    pdf.pagina_einde()
    uit = DOCS / "meldpunt.pdf"
    return pdf.opslaan(uit)


if __name__ == "__main__":
    print(maak_meldpunt())
