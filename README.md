<p align="center">
  <img src="docs/werdens-media-logo.png" alt="Werdens Media" width="132">
</p>
<h1 align="center">Werdens Media Media Ingest</h1>
<p align="center">Windows camera-media ingest · twee lokale kopieën · SHA-256-controle</p>

![Tests en Windows-build](https://github.com/Theberas04/werdens-media-media-ingest/actions/workflows/build.yml/badge.svg)

Eigen Werdens Media-pilotsoftware voor het gecontroleerd innemen van camerakaarten. De applicatie kopieert de volledige directorystructuur naar twee doelmappen, verifieert de inhoud met SHA-256 en schrijft een manifest. De bronkaart wordt niet gewist of gewijzigd.

## Download

Bij een GitHub Release vind je:

- `WerdensMediaMediaIngest.exe` — zelfstandig Windows-consoleprogramma; dubbelklik of start vanuit PowerShell.
- `WerdensMediaMediaIngest.zip` — programma plus handleiding en bouwplan.
- `WerdensMediaMediaIngest.iso` — data-disc met dezelfde software en documentatie. **Geen bootbare Windows-installatie-ISO.**

[Releases bekijken](https://github.com/Theberas04/werdens-media-media-ingest/releases)

## Gebruiken

Maak op beide SSD's vooraf doelmappen aan. Koppel de kaart en schijven aan, controleer zorgvuldig welke paden bij de bronkaart en de twee fysieke SSD's horen, en voer uit:

```powershell
.\WerdensMediaMediaIngest.exe --bron "E:\" --doel "F:\IRIS" "G:\IRIS" --kaart CAM-A-001 --productie "Pilot draaidag 1"
```

Kopieën verschijnen onder `<doel>/<productie>/<kaart-ID>/`. Bij elk doel wordt `WERDENS_MEDIA_SHA256.json` aangemaakt. Alleen `status: verified` geeft aan dat beide bestemmingen de checksumcontrole doorstonden.

## Veilig gebruik

- Gebruik twee afzonderlijke SSD's; twee mappen op dezelfde schijf zijn geen onafhankelijke kopieën.
- Laat de bronkaart ongemoeid totdat beide kopieën gecontroleerd zijn en je een extra, onafhankelijke kopie hebt.
- Onderbreking of fout? Behandel de ingest als onvolledig en controleer beide doelmappen. Bij stroomuitval tijdens het publiceren kan één bestemming al afgerond zijn.
- Deze pilot kiest geen bron- of doelschijven automatisch; geef de juiste paden handmatig op.

## Grenzen van v0.1

Geen touchscreen of GUI, automatische kaartdetectie, camera-profielen, proxies, cloudupload, encryptie van opslag, voortgangsbalk of hervatten na onderbreking. De onderdelenkeuze in het bouwplan veronderstelt CFexpress Type B en/of SD UHS-II; controleer de eigen cameramedia voordat je hardware aanschaft. Test de software eerst met niet-kritische testbestanden; zij is niet gevalideerd voor kritieke producties.

## Documenten

- [Gebruikershandleiding (PDF)](docs/handleiding.pdf)
- [Onderdelenlijst en bouwplan (PDF)](docs/bouwplan.pdf)

## Bouwen en testen vanuit broncode

Vereist Python 3.10+; de runtimecode gebruikt alleen de standaardbibliotheek.

```bash
python -m unittest discover -v
python werdens_media_ingest.py --help
```

De Windows Actions-workflow test de broncode, bouwt de `.exe` op Windows, voert de gebouwde executable uit met testmateriaal en maakt op Ubuntu de data-ISO. Start een releasebuild via Actions → `Windows build + ISO` → Run workflow. Geef een versienummer zoals `0.1.0` op om de drie downloads als GitHub Release-assets te publiceren.

## Licentie

© 2026 Tom Werdens. Alle rechten voorbehouden. Zie `LICENSE.txt`. Deze pilot is eigen Werdens Media-software; zij is geen Gravity Media-product en gebruikt geen Gravity Media IRIS-code.
