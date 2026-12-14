# Werdens Media Media Ingest

Een compacte Werdens Media-pilot voor het gecontroleerd innemen van camerakaarten: kopieer een kaart naar twee onafhankelijke bestemmingen, vergelijk de inhoud met SHA-256 en bewaar per kopie een controleerbaar manifest. De bronkaart wordt niet gewist of gewijzigd.

[![Build en tests](https://github.com/Theberas04/werdens-media-media-ingest/actions/workflows/build.yml/badge.svg?branch=main)](https://github.com/Theberas04/werdens-media-media-ingest/actions/workflows/build.yml)
[![Release v0.1.0](https://img.shields.io/badge/release-v0.1.0-20a982)](https://github.com/Theberas04/werdens-media-media-ingest/releases/latest)
[![Licentie: alle rechten voorbehouden](https://img.shields.io/badge/licentie-alle%20rechten%20voorbehouden-55657f)](#licentie)

[![Bekijk de ingest-console](docs/screenshots/02-resultaat.jpg)](docs/screenshots/02-resultaat.jpg)

> **Dit is op dit moment console-software, geen touchscreen- of GUI-app.** De beelden zijn verzorgde terminalpresentaties van uitvoer uit de echte CLI, niet opnamen van een Windows-desktopvenster. Ze tonen de helptekst, een succesvolle testrun en het SHA-256-manifest. De test gebruikte uitsluitend synthetische bestanden; er zijn geen echte cameramedia afgebeeld.

## In beeld

| Opdrachtregel | Gecontroleerde ingest |
|---|---|
| ![De echte helptekst van de consoleversie](docs/screenshots/01-help.jpg) | ![Geslaagde demo-run: drie testbestanden, twee bestemmingen, status verified](docs/screenshots/02-resultaat.jpg) |

| SHA-256-manifest |
|---|
| ![Manifestfragment met bestandshashes en twee geverifieerde bestemmingen](docs/screenshots/03-manifest.jpg) |

**Videorondleiding · 15 seconden · 1280×720 · H.264:** [Bekijk de console-demo](docs/video/media-ingest-console-demo.mp4)

De screenshots zijn 1280×720. In de run-afbeelding zijn alleen tijdelijke paden van de bouwmachine vervangen door korte SSD-labels; de getoonde status, bestandsnamen en checksums zijn uit een echte uitvoering van de ingestcode afkomstig.

## Download

Open [de nieuwste GitHub Release](https://github.com/Theberas04/werdens-media-media-ingest/releases/latest) voor:

- `WerdensMediaMediaIngest.exe` — Windows-consoleprogramma.
- `WerdensMediaMediaIngest.zip` — programma plus PDF-handleiding en bouwplan.
- `WerdensMediaMediaIngest.iso` — **niet-bootbare data-ISO** met software en documentatie; geen Windows-installatie-image.

## Gebruiken

Maak vooraf twee doelmappen op afzonderlijke SSD's. Koppel de kaart en schijven aan, controleer welke stations bij de bronkaart en de twee fysieke SSD's horen, en start in PowerShell:

```powershell
.\WerdensMediaMediaIngest.exe --bron "E:\" --doel "F:\IRIS" "G:\IRIS" --kaart CAM-A-001 --productie "Pilot draaidag 1"
```

De bestemmingsmappen moeten al bestaan. De kopieën komen in `<doel>/<productie>/<kaart-ID>/`; namen worden opgeschoond voor gebruik als mapnaam. Bij iedere kopie wordt `WERDENS_MEDIA_SHA256.json` aangemaakt. Alleen `status: verified` betekent dat beide bestemmingen zijn teruggelezen en SHA-256-controle doorstonden.

## Veilig gebruik

- Gebruik twee **fysiek onafhankelijke** SSD's; twee mappen op dezelfde schijf zijn geen twee back-ups.
- Bewaar de originele kaart totdat beide kopieën gecontroleerd zijn én er een extra onafhankelijke kopie is.
- De applicatie kiest geen stations automatisch. Controleer handmatig bron en doelen vóór elke run.
- Bij een fout of stroomonderbreking: behandel de ingest als onvolledig en controleer beide doelen. De eerste bestemming kan al afgerond zijn voordat de tweede klaar is.
- Test eerst met niet-kritische testbestanden. Deze pilot is nog niet gevalideerd met fysieke camera's, kaarten of kaartlezers en is niet bedoeld als bewezen productieworkflow.

## Wat v0.1 wel en niet doet

**Wel:** volledige directorystructuur kopiëren naar twee doelen, SHA-256-hashes vergelijken, manifest schrijven, bron ongemoeid laten en bestaande kaart/productie-mappen niet overschrijven.

**Nog niet:** GUI/touchscreen, automatische kaartdetectie, camera-profielen, proxies, cloudupload, opslagversleuteling, voortgangsbalk of hervatten na onderbreking.

## Documenten

- [Gebruikershandleiding (PDF)](docs/handleiding.pdf)
- [Onderdelenlijst en bouwplan (PDF)](docs/bouwplan.pdf)

## Testen en preview opnieuw maken

Vereist Python 3.10+; de ingestcode gebruikt alleen de standaardbibliotheek. Voer vanuit de repository uit:

```bash
python -m unittest discover -v
python werdens_media_ingest.py --help
```

De synthetische voorbeeldpagina's kunnen opnieuw worden opgebouwd met `python tools/build_visual_demo.py`; die voert de echte CLI uit op tijdelijke testbestanden. De screenshots zijn gemaakt met Chromium op 1280×720. De 15-secondenvideo kan opnieuw worden gerenderd met `python tools/make_visual_video.py` (vereist FFmpeg en FFprobe).

De GitHub Actions-workflow test de code, bouwt en rooktest de Windows-`.exe`, en maakt de data-ISO. De nieuwste uitvoering staat bij [Actions](https://github.com/Theberas04/werdens-media-media-ingest/actions).

## Licentie en herkomst

© 2026 Tom Werdens. Alle rechten voorbehouden. Zie [LICENSE.txt](LICENSE.txt). Dit is eigen Werdens Media-pilotsoftware; geen Gravity Media-product, geen affiliatie en geen overgenomen Gravity Media IRIS-code.
