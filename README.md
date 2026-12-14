# Werdens Media Media Ingest

Een compacte Werdens Media-pilot voor het gecontroleerd innemen van camerakaarten. Er zijn twee manieren om mee te werken: een **desktopdashboard** met kiesbare functies en een **opdrachtregelversie** voor scriptgebruik. Beide kopiëren een kaart naar twee onafhankelijke bestemmingen, vergelijken de inhoud met SHA-256 en bewaren per kopie een controleerbaar manifest. De bronkaart wordt niet gewist of gewijzigd.

[![Build en tests](https://github.com/Theberas04/werdens-media-media-ingest/actions/workflows/build.yml/badge.svg?branch=main)](https://github.com/Theberas04/werdens-media-media-ingest/actions/workflows/build.yml)
[![Release v0.2.0](https://img.shields.io/badge/release-v0.2.0-20a982)](https://github.com/Theberas04/werdens-media-media-ingest/releases/latest)
[![Licentie: alle rechten voorbehouden](https://img.shields.io/badge/licentie-alle%20rechten%20voorbehouden-55657f)](#licentie)

[![Dashboard met kiesbare functies](docs/screenshots/dashboard-overzicht.png)](docs/screenshots/dashboard-overzicht.png)

## Dashboard

`WerdensMediaIngestDashboard.exe` opent een lokaal Windows-venster met links vier werkruimtes. Er is geen server, account of internetverbinding nodig.

- **Overzicht** — de veilige workflow in één regel: bronkaart → twee onafhankelijke kopieën → SHA-256-controle.
- **Nieuwe ingest** — mappen kiezen met Bladeren, kaart-ID en productie invullen, een bevestigingsvakje aanvinken en starten. Het kopiëren en verifiëren loopt op de achtergrond, zodat het venster reageert.
- **Kopie controleren** — een `WERDENS_MEDIA_SHA256.json` van een eerdere ingest kiezen en de kopie opnieuw laten doorrekenen: ontbrekende, gewijzigde en niet-geregistreerde bestanden worden apart gemeld.
- **Documenten** — de handleiding en het bouwplan openen vanuit de app.

| Overzicht | Nieuwe ingest |
|---|---|
| ![Dashboardoverzicht met drie functiekaarten](docs/screenshots/dashboard-overzicht.png) | ![Ingestformulier met bronkaart, twee SSD-doelen en veiligheidsbevestiging](docs/screenshots/dashboard-ingest.png) |

| Resultaat van de ingest | Kopie controleren |
|---|---|
| ![Resultaatvak met status, kaart-ID en beide manifestpaden](docs/screenshots/dashboard-resultaat.png) | ![Controlescherm met gekozen manifestbestand en geslaagde controle](docs/screenshots/dashboard-controle.png) |

| Afwijkingen worden bij naam gemeld |
|---|
| ![Controlescherm met een gewijzigd bestand en een bestand dat niet in het manifest staat](docs/screenshots/dashboard-afwijking.png) |

Deze beelden komen uit de echte Windows-versie zoals die in de bouwpijplijn wordt gestart; de testbestanden zijn synthetisch en er zijn geen klantmedia te zien.

## Opdrachtregel

De consoleversie blijft bestaan voor onbeheerd en gescript gebruik:

```powershell
.\WerdensMediaMediaIngest.exe --bron "E:\" --doel "F:\IRIS" "G:\IRIS" --kaart CAM-A-001 --productie "Pilot draaidag 1"
.\WerdensMediaMediaIngest.exe --controleer "F:\IRIS\Pilot_draaidag_1\CAM-A-001\WERDENS_MEDIA_SHA256.json"
```

De bestemmingsmappen moeten al bestaan. De kopieën komen in `<doel>/<productie>/<kaart-ID>/`; namen worden opgeschoond voor gebruik als mapnaam. Bij iedere kopie wordt `WERDENS_MEDIA_SHA256.json` aangemaakt. Alleen `status: verified` betekent dat beide bestemmingen zijn teruggelezen en de SHA-256-controle doorstonden.

| Helptekst | Gecontroleerde ingest | SHA-256-manifest |
|---|---|---|
| ![De echte helptekst van de consoleversie](docs/screenshots/01-help.jpg) | ![Geslaagde run: drie testbestanden, twee bestemmingen, status verified](docs/screenshots/02-resultaat.jpg) | ![Manifestfragment met bestandshashes en twee geverifieerde bestemmingen](docs/screenshots/03-manifest.jpg) |

**Videorondleiding · 15 seconden · 1280×720 · H.264:** [Bekijk de console-demo](docs/video/media-ingest-console-demo.mp4)

In de console-afbeeldingen zijn alleen tijdelijke paden van de bouwmachine vervangen door korte SSD-labels; de getoonde status, bestandsnamen en checksums komen uit een echte uitvoering van de ingestcode.

## Download

Open [de nieuwste GitHub Release](https://github.com/Theberas04/werdens-media-media-ingest/releases/latest) voor:

- `WerdensMediaIngestDashboard.exe` — Windows-desktopdashboard met de vier werkruimtes hierboven.
- `WerdensMediaMediaIngest.exe` — opdrachtregelversie voor ingest en controle.
- `WerdensMediaMediaIngest.zip` — beide programma's plus PDF-handleiding en bouwplan.
- `WerdensMediaMediaIngest.iso` — **niet-bootbare data-ISO** met dezelfde inhoud; geen Windows-installatie-image.

## Veilig gebruik

- Gebruik twee **fysiek onafhankelijke** SSD's; twee mappen op dezelfde schijf zijn geen twee back-ups.
- Bewaar de originele kaart totdat beide kopieën gecontroleerd zijn én er een extra onafhankelijke kopie is.
- De software kiest geen stations automatisch. Controleer bron en doelen vóór elke run.
- Bij een fout of stroomonderbreking: behandel de ingest als onvolledig en controleer beide doelen. De eerste bestemming kan al afgerond zijn voordat de tweede klaar is.
- Test eerst met niet-kritische bestanden. Deze pilot is nog niet gevalideerd met fysieke camera's, kaarten of kaartlezers en is niet bedoeld als bewezen productieworkflow.

## Wat v0.2 wel en niet doet

**Wel:** dashboard met kiesbare functies, volledige directorystructuur kopiëren naar twee doelen, SHA-256-hashes vergelijken, manifest schrijven, een bestaande kopie opnieuw controleren, bron ongemoeid laten en bestaande kaart/productie-mappen niet overschrijven.

**Nog niet:** automatische kaartdetectie, camera-profielen, proxies, cloudupload, opslagversleuteling, voortgangspercentage per bestand, hervatten na onderbreking en een indeling voor een vast aanraakscherm in een kioskbehuizing.

## Documenten

- [Gebruikershandleiding (PDF)](docs/handleiding.pdf)
- [Onderdelenlijst en bouwplan (PDF)](docs/bouwplan.pdf)

## Testen en preview opnieuw maken

Vereist Python 3.10+; de ingestcode gebruikt alleen de standaardbibliotheek. Het dashboard gebruikt `tkinter`, dat bij de Windows-versie van Python wordt meegeleverd. Voer vanuit de repository uit:

```bash
python -m unittest discover -v
python werdens_media_ingest.py --help
```

De synthetische voorbeeldpagina's kunnen opnieuw worden opgebouwd met `python tools/build_visual_demo.py`; die voert de echte CLI uit op tijdelijke testbestanden. De screenshots zijn gemaakt met Chromium op 1280×720. De 15-secondenvideo kan opnieuw worden gerenderd met `python tools/make_visual_video.py` (vereist FFmpeg en FFprobe). Het dashboard heeft `python main_gui.py --selftest rapport.json` om zonder venster te controleren dat het scherm wordt opgebouwd en dat een synthetische ingest plus controle slaagt.

De GitHub Actions-workflow test de code, bouwt en rooktest beide Windows-programma's, legt het dashboard vast en maakt de data-ISO. De nieuwste uitvoering staat bij [Actions](https://github.com/Theberas04/werdens-media-media-ingest/actions).

## Licentie en herkomst

© 2026 Tom Werdens. Alle rechten voorbehouden. Zie [LICENSE.txt](LICENSE.txt). Dit is eigen Werdens Media-pilotsoftware; geen Gravity Media-product, geen affiliatie en geen overgenomen Gravity Media IRIS-code.
