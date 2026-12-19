# De appliance: een pc die alleen de innamesoftware doet

De appliance-schijf (`WerdensMediaMediaIngestAppliance.iso`) maakt van een pc een innamemachine:
hij start op met BIOS of UEFI en staat meteen in de software, scherm vol, zonder bureaublad en
zonder knoppen om uit te breken. Dit is bedoeld voor de pc in de flight case — het apparaat dat
beeldmateriaal inneemt, opslaat en verstuurt.

## Wat deze schijf is

De schijf begint met de officiële Debian-live-schijf (standaard, zonder bureaublad). Daar zit onze
laag bovenop:

* de software in `/opt/werdens-media-ingest`;
* een X-scherm (`xserver-xorg-core`, `xinit`) en `python3-tk`, meer niet;
* de kiosk die na het inloggen meteen de software start in volledig scherm (`--kiosk`);
* een opstartdienst (`mediamount`) die schijven met een label dat met `WMEDI` begint automatisch
  onder `/media/<label>` koppelt, met lezen en schrijven, zodat het innemen niet vastloopt op een
  schijf die nog niet gekoppeld is;
* `LEESMIJ.TXT` in de wortel van de schijf.

De documenten en de optieboeken staan niet meer op de schijf; die zijn op verzoek van de eigenaar
uit de software en van de schijven gehaald.

Er is geen bureaublad, geen vensterbeheer, geen browser en geen kantoorpakket. Wat je ziet is de
software.

## Op een USB-stick of schijf zetten

Schrijf het bestand als schijfkopie weg (bijvoorbeeld met Rufus op Windows, "DD-modus", of met
`dd` op Linux):

```sh
sudo dd if=WerdensMediaMediaIngestAppliance.iso of=/dev/sdX bs=8M status=progress oflag=sync
```

Let op: dit wist de hele stick. Daarna start de pc ermee op (in de BIOS/UEFI de USB als
opstartbron kiezen; bij UEFI kan Secure Boot uit moeten staan).

## Beeldmateriaal opslaan

Sluit de schijf met het beeldmateriaal aan en geef hem een label dat met `WMEDI` begint
(bijvoorbeeld `WMEDI-01`). De appliance koppelt hem automatisch onder `/media/WMEDI-01`, met lezen
én schrijven. Schijven met een ander label worden met rust gelaten; de schijf waar het systeem van
opstart wordt nooit aangeraakt, ook niet als die toevallig zo heet. In de software kies je de map
op die schijf als bestemming voor de ingest.

## Versturen

Het versturen van het materiaal gaat via OneDrive; dat stel je in de software in (scherm
Instellingen). Vraag bij Werdens Media naar het account als je het niet zeker weet.

## Onderhoud: eruit komen als je erin zit

* `Ctrl+Alt+F2` geeft een console. Log in als gebruiker `user` met het standaardwachtwoord `live`
  van deze schijf; met `sudo` kun je beheertaken doen. **Verander dat wachtwoord** als de pc buiten
  de deur komt te staan.
* `Ctrl+Alt+F1` brengt je terug naar het scherm van de software.
* De kiosk schrijft wat hij doet naar `~/werdens-kiosk.log`; als de software drie keer binnen tien
  seconden stopt, stopt de kiosk met herstarten en blijft de console staan in plaats van te blijven
  proberen.

## Wat deze schijf bewust niet doet

* **Geen Windows.** Een schijf die Windows installeert kunnen we niet leveren; dat is Microsoft's
  gereedschap en licentie. Wil je Windows op de pc houden, gebruik dan de Windows-versie van de
  software en zet de pc in kioskstand. Een schijf die het hele systeem *is*, is Linux.
* **Niets anders dan de software.** Er staat geen extra software op; wat er niet op staat kan ook
  niet afleiden of kapotgaan.
* **Het systeem zelf is vluchtig.** De appliance loopt in het geheugen (zoals elke live-schijf): wat
  je in de software instelt, staat na een herstart weer op de standaardwaarden. Het beeldmateriaal
  staat op de gekoppelde schijven en blijft dus staan. Wil je de instellingen bewaren, maak dan een
  partitie met het label `persistence` op de stick; dan bewaart Debian live alles onder `/home`.

## Zelf bouwen

```sh
tools/build_appliance_iso.sh uit/WerdensMediaMediaIngestAppliance.iso
```

Het script haalt de Debian-live-schijf op (en controleert de som), pakt hem uit, pakt het systeem
uit met `unsquashfs`, haalt de extra pakketten rechtstreeks uit de Debian-spiegel
(`tools/fetch_debian_packages.py`, zonder root), zet de software en de kiosk-inrichting erin, zet het
opstartmenu in het Nederlands (met `tools/appliance_menu.py`) en stelt de schijf samen met xorriso.
Daarna controleert het script dat de schijf met BIOS én UEFI opstart en dat de software erop staat.

De pijplijn doet precies hetzelfde en start de schijf daarna echt op in QEMU (BIOS en UEFI,
`tools/appliance_boot_test.py`) tot de software in beeld komt; die schermafdrukken en de seriële
logboeken worden bij de uitvoering bewaard. Zonder die proef gaat er geen appliance de deur uit.
