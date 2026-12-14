#!/usr/bin/env python3
"""Bouwt het optieboek (HTML + A4-PDF) met vijftig aanvullende opties.

Tekst en opmaak staan in dit bestand, zodat het document net als de rest van de
documentatie opnieuw te maken is. De PDF wordt met Chromium geprint.
"""
from __future__ import annotations

import json
import os
import subprocess
import sys
import tempfile
import time
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, "/home/hermes/tools")

HTML_PATH = ROOT / "docs" / "opties-voor-de-software.html"
PDF_PATH = ROOT / "docs" / "opties-voor-de-software.pdf"
CHROME = Path("/home/hermes/.hermes/tools/chromium-1254/chrome-linux64/chrome")

GROUPS: list[tuple[str, str, list[tuple[str, str]]]] = [
    ("A", "Ingest en veiligheid", [
        ("Droogloop", "Laat de volledige kopieerlijst zien zonder één byte te schrijven. Ideaal om een nieuwe kaart of camera te controleren voordat je echt begint."),
        ("Leesfoutenrapport", "Een beschadigd bestand op de kaart stopt niet de hele ingest: je krijgt per bestand te zien wat niet leesbaar was."),
        ("Keuze van controlesom", "SHA-256 blijft de norm; voor extreem grote volumes is er een snellere variant, met een duidelijke waarschuwing erbij."),
        ("Bestandsfilters en uitsluitlijsten", "Systeembestanden, camera-thumbnails en tijdelijke bestanden worden overgeslagen in plaats van meegekopieerd."),
        ("Minimale bestandsgrootte", "Lege of verdacht kleine bestanden worden apart gemarkeerd zodat je ze kunt controleren."),
        ("Twee-persoonscontrole", "Een tweede gebruiker moet een kritieke ingest goedkeuren voordat de kaart wordt vrijgegeven."),
        ("Kaart-ID-controle", "Waarschuwing wanneer dezelfde kaart-ID al eerder is ingenomen, met de mogelijkheid de twee naast elkaar te leggen."),
        ("Voorrang voor kleine bestanden", "Eerst de kleine bestanden, zodat een preview snel compleet is terwijl de grote bestanden nog lopen."),
        ("Onderbrekingspunt", "Na een crash of stroomuitval gaat de ingest verder bij het laatste volledig geverifieerde bestand."),
        ("Rustiger kopiëren", "Een instelbare vertraging per bestand voor oudere kaartlezers of lezers die warm worden."),
    ]),
    ("B", "Opslag en hardware", [
        ("SMART-controle vooraf", "Restlevensduur en temperatuur van beide SSD's voordat je begint, met een waarschuwing bij een schijf die op zijn eind loopt."),
        ("NAS- of serverbestemming", "Naast de SSD's automatisch een extra kopie naar een netwerkshare of server."),
        ("Vooraf mappen aanmaken", "De productiemap en beide kaartmappen worden volgens de conventie aangemaakt, zodat je niet handmatig hoeft te klikken."),
        ("Veilig ontkoppelen", "De kaart na een geslaagde ingest in één klik netjes loskoppelen in plaats van via Windows te zoeken."),
        ("Twee kaarten tegelijk", "Twee kaartlezers parallel innemen naar aparte mappen, voor draaidagen met veel kaarten."),
        ("Blokniveau-verificatie", "Voor kritieke dagen een tweede controlelaag die op blokniveau vergelijkt in plaats van per bestand."),
        ("Ruimteprognose", "Vooraf melden of deze draaidag nog op beide SSD's past, en welke schijf het eerst vol raakt."),
    ]),
    ("C", "Netwerk en cloud", [
        ("Extra clouddoelen", "Naast OneDrive ook SharePoint, Google Drive of S3-compatibele opslag als bestemming."),
        ("Uploadvenster", "Uploads alleen binnen ingestelde uren, zodat ze niet met ander netwerkverkeer botsen."),
        ("Versleutelde upload", "Per productie een wachtwoord dat de bestanden in de cloud beveiligt."),
        ("Duidelijke wachtrijstatus", "In één oogopslag zien dat bijvoorbeeld drie draaidagen op internet wachten, met de oudste bovenaan."),
        ("Uploadbewijs per bestand", "Een logboek met tijd, doelpad en controlesom per bestand, te exporteren als bewijs."),
        ("Cloudmap per klant", "De mapstructuur in de cloud automatisch per klant, productie en datum."),
        ("Netwerkshare als bestemming", "Direct naar de redactieserver kopiëren als alternatief voor of naast de cloud."),
    ]),
    ("D", "Accounts en rechten", [
        ("Eigen rollen samenstellen", "Zelf rollen bouwen uit losse rechten in plaats van de vier vaste rollen."),
        ("Pincode of kaartlezer", "Een tweede factor naast het wachtwoord, voor machines waar meerdere mensen werken."),
        ("Wachtwoordverloop", "Verplicht wijzigen na een instelbaar aantal dagen."),
        ("Tijdgebonden toegang", "Een operator alleen toegang geven tijdens draaidagen en binnen bepaalde uren."),
        ("Gastaccount voor de klant", "De klant of productiebegeleider kan meekijken zonder iets te kunnen wijzigen."),
        ("Productietoewijzing per gebruiker", "Iemand ziet en bedient alleen de producties waaraan hij of zij is toegewezen."),
        ("Rechten per productie", "Upload toestaan voor de ene productie en niet voor de andere."),
    ]),
    ("E", "Rapportage en bewijs", [
        ("Afleverbewijs als PDF", "Per draaidag een rapport met kaarten, bestandsaantallen, hashes en een handtekeningveld."),
        ("Hashlijst als CSV", "De volledige controlelijst als spreadsheet voor de klant, de eindregie of het archief."),
        ("Schermafdruk in het rapport", "Het resultaatscherm wordt als afbeelding aan het bewijs toegevoegd."),
        ("Doorzoekbaar logboek", "Filteren op gebruiker, kaart, productie en datum in plaats van een lange lijst."),
        ("Melding bij een mislukte controle", "Niet alleen een rode tekst op het scherm, maar ook een bericht naar jou of de dienstdoende persoon."),
        ("Wekelijkse samenvatting", "Kaarten, verwerkte terabytes en mislukte uploads in één overzicht."),
    ]),
    ("F", "Media en preview", [
        ("Proxykeuze", "Proxies in DNxHR of H.264 met instelbare kwaliteit per productie."),
        ("Contactsheet per kaart", "Eén vel met thumbnails van alle clips, zodat je in één blik ziet wat er op de kaart staat."),
        ("Geluidscontrole", "Waarschuwing bij clips zonder geluidsspoor, zodat je dat op de set nog kunt oplossen."),
        ("Metadatacontrole", "Tijdcode, cameranaam en clipnummer uit de bestanden lezen en naast de ingest leggen."),
        ("Reviewupload", "Alleen de proxies naar Frame.io of Vimeo voor beoordeling op afstand, zonder de originelen te versturen."),
        ("Automatisch hernoemen", "Bestandsnamen volgens de productieconventie, bijvoorbeeld met productiedatum en kaart-ID."),
    ]),
    ("G", "Werkproces op de set", [
        ("Werkbon per kaart", "Wie bracht de kaart, welke camera, welke scène; vastgelegd bij de ingest."),
        ("Draaidagplanning", "Geplande kaarten met een afvinklijst, zodat je ziet wat er nog moet komen."),
        ("Terugkoppeling naar de set", "\"Kaart 4 van 6 binnen\", zodat de set weet dat het materiaal veilig staat."),
        ("Sjablonen per klant", "Vooraf ingestelde paden, namen en uploaddoelen per klant of terugkerende productie."),
    ]),
    ("H", "Beheer en onderhoud", [
        ("Automatisch bijwerken", "Nieuwe versies ophalen van een releasekanaal, met de mogelijkheid terug te rollen naar de vorige versie."),
        ("Instellingen exporteren", "Gebruikers, rechten en instellingen in één bestand bewaren en op een andere machine terugzetten."),
        ("Diagnosebundel", "Logboeken, schijfstatus en versie-info in één ZIP-bestand voor support."),
    ]),
]

CSS = """
@page{size:A4;margin:16mm 15mm 17mm}
*{box-sizing:border-box}
body{font:10pt/1.5 Arial,sans-serif;color:#0f172a;margin:0}
header{display:flex;align-items:center;gap:14px;border-bottom:3px solid #2ea3f2;padding:0 0 10px;margin-bottom:18px}
header img{width:58px;height:auto}
header b{font-size:13pt;letter-spacing:.04em}
header small{display:block;color:#64748b;font-size:8pt;letter-spacing:.14em}
.cover{height:252mm;display:flex;flex-direction:column;justify-content:center;page-break-after:always;background:linear-gradient(145deg,#f4f7fb,#fff 60%);padding:18mm;border-left:7px solid #2ea3f2}
.cover img{width:126px;margin-bottom:26px}
.cover h1{font-size:33pt;line-height:1.08;margin:0 0 12px}
.cover h1 span{color:#1e73be}
.cover p{font-size:13pt;color:#475569;max-width:132mm}
.pill{display:inline-block;background:#e8f4fd;color:#1e73be;padding:7px 12px;border-radius:20px;font-size:9pt;font-weight:bold;margin-bottom:14px;width:max-content}
.bar{height:4px;background:linear-gradient(90deg,#5ff0e8,#2ea3f2,#1e73be);margin:14px 0 10px}
.cover .foot{margin-top:auto;color:#64748b;font-size:9pt}
h2{font-size:15pt;color:#1e73be;border-bottom:1px solid #e3eaf4;padding-bottom:4px;margin:16px 0 8px;break-after:avoid}
.letter{display:inline-block;background:#2ea3f2;color:#fff;border-radius:6px;padding:2px 8px;font-size:11pt;margin-right:8px}
ol.opties{list-style:none;margin:0;padding:0}
ol.opties li{display:flex;gap:9px;margin:0 0 7px;break-inside:avoid}
.nr{flex:0 0 21px;height:21px;border-radius:50%;background:#e8f4fd;color:#1e73be;font-weight:bold;font-size:8.5pt;text-align:center;padding-top:2px}
li b{color:#0f172a}
li span{color:#475569}
.notice{background:#e8f4fd;border-left:4px solid #2ea3f2;padding:10px 13px;margin:12px 0}
.warning{background:#fff7ed;border-left:4px solid #f59e0b;padding:10px 13px;margin:12px 0}
.small{font-size:8.5pt;color:#64748b}
footer{margin-top:20px;border-top:1px solid #e3eaf4;padding-top:6px;font-size:8pt;color:#64748b}
table{width:100%;border-collapse:collapse;margin:8px 0}
th,td{border:1px solid #e3eaf4;padding:6px 8px;font-size:9.5pt;text-align:left;vertical-align:top}
th{background:#f4f7fb;color:#1e73be}
"""


def build_html() -> str:
    total = sum(len(items) for _, _, items in GROUPS)
    delen = []
    nummer = 0
    for letter, titel, items in GROUPS:
        rijen = []
        for naam, uitleg in items:
            nummer += 1
            rijen.append(f'<li><div class="nr">{nummer}</div><div><b>{naam}</b> — <span>{uitleg}</span></div></li>')
        delen.append(
            f'<h2><span class="letter">{letter}</span>{titel}</h2>'
            f'<ol class="opties">{"".join(rijen)}</ol>'
        )
    body = "".join(delen)
    return f"""<!doctype html><html lang="nl"><head><meta charset="utf-8">
<title>Werdens Media — Media Ingest | Optieboek</title><style>{CSS}</style></head><body>
<section class="cover"><img src="werdens-media-logo.png">
<div class="pill">WERDENS MEDIA · MEDIA INGEST</div>
<h1>Optieboek<br><span>vijftig uitbreidingen</span></h1>
<p>Vijftig aanvullende functies voor de eigen ingest-software, bovenop de twintig opties en de veertien gekozen uitbreidingen.</p>
<div class="bar"></div>
<p class="small">Alle opties zijn in het Nederlands beschreven en gesorteerd op onderwerp. {total} opties in acht groepen.</p>
<div class="foot">Eigen software voor Werdens Media · 15 december 2026</div></section>
<header><img src="werdens-media-logo.png"><div><b>WERDENS MEDIA</b><small>MEDIA INGEST · OPTIEBOEK</small></div></header>
<div class="notice"><b>Hoe dit boek te gebruiken.</b> Kies per groep de opties die je echt nodig hebt en nummer ze in volgorde van belang. Niet alles hoeft tegelijk: elke optie is los te bouwen. Opties die de veiligheid van het materiaal raken — leesfoutenrapport, onderbrekingspunt, twee-persoonscontrole, blokniveau-verificatie — zijn het meest waard op drukke draaidagen.</div>
{body}
<h2><span class="letter">✓</span>Aanbevolen eerste keuze</h2>
<table><tr><th>Volgorde</th><th>Optie</th><th>Waarom eerst</th></tr>
<tr><td>1</td><td>Onderbrekingspunt (9)</td><td>Voorkomt dat een lange ingest bij een hapering helemaal opnieuw moet.</td></tr>
<tr><td>2</td><td>Droogloop (1)</td><td>Laat vooraf zien wat er gekopieerd wordt; kost geen tijd en voorkomt fouten.</td></tr>
<tr><td>3</td><td>Ruimteprognose (17)</td><td>Voorkomt dat een ingest halverwege stopt omdat een SSD vol raakt.</td></tr>
<tr><td>4</td><td>Leesfoutenrapport (2)</td><td>Maakt zichtbaar welk bestand op de kaart niet goed is, in plaats van alles te stoppen.</td></tr>
<tr><td>5</td><td>SMART-controle vooraf (11)</td><td>Een schijf die op zijn eind loopt, wil je weten vóór je gaat kopiëren.</td></tr>
</table>
<div class="warning"><b>Wat bewust niet in dit boek staat.</b> Functies die het materiaal zelf in gevaar brengen: de bronkaart formatteren vanuit deze software, en de SSD-kopie automatisch verwijderen na de upload. De tweede kopie is je vangnet; die hoort te blijven staan.</div>
<footer>Werdens Media · Optieboek bij Media Ingest · Dit document hoort bij de eigen pilotsoftware en is geen Gravity Media-product.</footer>
</body></html>"""


def print_pdf(html_path: Path, pdf_path: Path) -> None:
    from cdp import CDP

    profile = Path(tempfile.mkdtemp(prefix="opties-pdf-", dir=tempfile.gettempdir()))
    env = dict(os.environ)
    env["LD_LIBRARY_PATH"] = ":".join([
        "/home/hermes/.local/lib",
        "/home/hermes/.local/chromelibs/root/usr/lib/x86_64-linux-gnu",
        "/home/hermes/.local/chromelibs/usr/lib/x86_64-linux-gnu",
        "/home/hermes/.local/chromedeps/root/usr/lib/x86_64-linux-gnu",
        env.get("LD_LIBRARY_PATH", ""),
    ])
    process = subprocess.Popen(
        [str(CHROME), "--headless=new", "--no-sandbox", "--disable-gpu", "--disable-dev-shm-usage",
         "--remote-debugging-port=0", f"--user-data-dir={profile}", "--hide-scrollbars",
         "--no-first-run", "--no-default-browser-check", "about:blank"],
        env=env, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
    )
    try:
        active = profile / "DevToolsActivePort"
        deadline = time.time() + 20
        while time.time() < deadline and not active.exists():
            if process.poll() is not None:
                raise RuntimeError(f"Chromium stopte met code {process.returncode}")
            time.sleep(0.1)
        port = int(active.read_text().splitlines()[0])
        url = html_path.as_uri()
        request = urllib.request.Request(f"http://127.0.0.1:{port}/json/new?{url}", method="PUT")
        with urllib.request.urlopen(request, timeout=10) as answer:
            tab = json.load(answer)
        client = CDP(tab["webSocketDebuggerUrl"])
        client.call("Page.enable")
        client.call("Page.navigate", url=url)
        for _ in range(60):
            client.wacht(0.2)
            if client.js("document.readyState") == "complete" and client.js("document.images.length"):
                break
        titel = client.js("document.title")
        if "Optieboek" not in (titel or ""):
            raise RuntimeError(f"Onverwachte pagina geladen: {titel}")
        result = client.call("Page.printToPDF", printBackground=True, preferCSSPageSize=True,
                             paperWidth=8.27, paperHeight=11.69, marginTop=0, marginBottom=0,
                             marginLeft=0, marginRight=0)
        import base64

        pdf_path.write_bytes(base64.b64decode(result["data"]))
        client.sok.close()
    finally:
        process.terminate()
        try:
            process.wait(timeout=5)
        except subprocess.TimeoutExpired:
            process.kill()
            process.wait()
        import shutil

        shutil.rmtree(profile, ignore_errors=True)


def main() -> int:
    html_path = HTML_PATH
    html_path.parent.mkdir(parents=True, exist_ok=True)
    html_path.write_text(build_html(), encoding="utf-8")
    print_pdf(html_path, PDF_PATH)
    data = PDF_PATH.read_bytes()
    pages = data.count(b"/Type /Page") - data.count(b"/Type /Pages")
    if not data.startswith(b"%PDF"):
        raise SystemExit("Geen geldige PDF geschreven")
    if pages < 3:
        raise SystemExit(f"Te weinig pagina's in de PDF: {pages}")
    print(json.dumps({
        "html": str(html_path),
        "pdf": str(PDF_PATH),
        "pages": pages,
        "bytes": len(data),
        "opties": sum(len(items) for _, _, items in GROUPS),
    }, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
