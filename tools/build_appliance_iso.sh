#!/bin/bash
# Bouwt de appliance-schijf: een pc die alleen de innamesoftware doet.
#
# De schijf begint met de officiële Debian-live-schijf (standaard, zonder bureaublad) en zet daar
# onze eigen laag bovenop: de software, een klein X-scherm, en een kiosk-gebruiker die na het
# opstarten meteen in de app staat. Er is geen bureaublad, geen vensterbeheer en geen afsluitknop;
# onderhoud gaat via de console (Ctrl+Alt+F2).
#
# Alles gebeurt zonder root: de schijf wordt uitgepakt met xorriso, het systeem erin met
# unsquashfs, de extra pakketten komen uit de Debian-spiegel via tools/fetch_debian_packages.py
# (die haalt alleen op en pakt uit), en de nieuwe schijf wordt met xorriso samengesteld. Wat root
# zou vragen (debootstrap, chroot) is hier bewust niet nodig; deze werkwijze is met de hand
# nagekeken en werkt ook op een bouwserver zonder rechten.
#
# Gebruik:
#   tools/build_appliance_iso.sh [uitvoerbestand.iso]
#   BASIS_ISO=/pad/naar/debian-live.iso tools/build_appliance_iso.sh
#
# Omgeving:
#   BASIS_ISO   bestaande Debian-live-schijf (anders wordt hij opgehaald en op de som gecontroleerd)
#   BASIS_URL   afwijkende downloadplek
#   WERKMAP     bouwmap (standaard build/appliance)
#   VERSIE      versie in de labels (standaard uit docs/versie of 0.0.0)
set -eu

WORTEL="$(cd "$(dirname "$0")/.." && pwd)"
cd "$WORTEL"
WERKMAP="${WERKMAP:-build/appliance}"
UIT="${1:-build/WerdensMediaMediaIngestAppliance.iso}"
SUITE="${SUITE:-trixie}"
ARCH="${ARCH:-amd64}"
SPIEGEL="${SPIEGEL:-https://deb.debian.org/debian}"
LIVE_MAP="https://cdimage.debian.org/debian-cd/current-live/${ARCH}/iso-hybrid"
VERSIE="${VERSIE:-$(python3 -c "import re,pathlib; t=pathlib.Path('applicatie/dashboard_ui.py').read_text(encoding='utf-8'); print(re.search(r'APP_VERSION = \"([^\"]+)\"', t).group(1))" 2>/dev/null || echo 0.0.0)}"
SCHIJF_NAAM="WERDENS_MEDIA_INGEST"
APP_MAP="/opt/werdens-media-ingest"

# Pakketten die op de schijf bij moeten: een X-scherm, een toetsenbordindeling, lettertypes en
# tkinter. De rest van Debian zit al op de live-schijf.
PAKKETTEN=(
  xserver-xorg-core xserver-xorg-video-all xserver-xorg-input-all xinit xauth
  x11-xserver-utils x11-utils x11-xkb-utils xkeyboard-config
  fonts-dejavu-core fonts-dejavu-mono dbus-x11 libgl1 libglx-mesa0 python3-tk
)

zeg() { printf '\n=== %s ===\n' "$*"; }
fout() { printf '\nFOUT: %s\n' "$*" >&2; exit 1; }

for gereedschap in xorriso unsquashfs mksquashfs curl python3 md5sum; do
  command -v "$gereedschap" >/dev/null 2>&1 || fout "$gereedschap ontbreekt; installeer dat eerst (apt-get install xorriso squashfs-tools curl python3)."
done

zeg "1/9 Werkmap leegmaken"
rm -rf "$WERKMAP"
mkdir -p "$WERKMAP"
BASIS_ISO="${BASIS_ISO:-}"

if [ -z "$BASIS_ISO" ]; then
  zeg "2/9 De Debian-live-schijf ophalen (ongeveer 1 GB)"
  mkdir -p "$WERKMAP/basis"
  if [ -z "${BASIS_URL:-}" ]; then
    BASIS_URL="$(curl -fsSL --max-time 120 "$LIVE_MAP/" | grep -o "debian-live-[0-9.]*-${ARCH}-standard\.iso" | head -1)"
    [ -n "$BASIS_URL" ] || fout "kon op $LIVE_MAP geen standaard live-schijf vinden"
    BASIS_URL="$LIVE_MAP/$BASIS_URL"
  fi
  BASISSOM="$(curl -fsSL --max-time 120 "$(dirname "$BASIS_URL")/SHA256SUMS" \
    | awk -v naam="$(basename "$BASIS_URL")" '{ n = $2; sub(/^\*/, "", n); if (n == naam) { print $1; exit } }')"
  BASIS_ISO="$WERKMAP/basis/$(basename "$BASIS_URL")"
  curl -fL --retry 3 --max-time 3600 -o "$BASIS_ISO" "$BASIS_URL" || fout "ophalen van $BASIS_URL mislukte"
  if [ -n "$BASISSOM" ]; then
    echo "$BASISSOM  $BASIS_ISO" | sha256sum -c - || fout "de opgehaalde schijf klopt niet met de som van Debian"
    echo "som gecontroleerd: $(basename "$BASIS_ISO")"
  else
    echo "LET OP: geen SHA256SUMS gevonden bij $BASIS_URL; de som is niet gecontroleerd"
  fi
else
  zeg "2/9 Bestaande schijf gebruiken: $BASIS_ISO"
  [ -f "$BASIS_ISO" ] || fout "BASIS_ISO bestaat niet: $BASIS_ISO"
fi

zeg "3/9 De schijf uitpakken"
ISO_MAP="$WERKMAP/iso"
mkdir -p "$ISO_MAP"
xorriso -osirrox on -indev "$BASIS_ISO" -extract / "$ISO_MAP" >/dev/null 2>&1 || fout "uitpakken van de schijf mislukte"
chmod -R u+w "$ISO_MAP"
[ -f "$ISO_MAP/live/filesystem.squashfs" ] || fout "geen live/filesystem.squashfs op de schijf; is dit wel een Debian-live-schijf?"

zeg "4/9 Het systeem uitpakken (dit duurt even)"
ROOTFS="$WERKMAP/rootfs"
unsquashfs -f -d "$ROOTFS" "$ISO_MAP/live/filesystem.squashfs" >/dev/null || fout "uitpakken van het systeem mislukte"
echo "uitgepakt in $ROOTFS"

zeg "5/9 Extra pakketten erbij halen: ${PAKKETTEN[*]}"
python3 tools/fetch_debian_packages.py --alles --doel "$ROOTFS" --suite "$SUITE" --arch "$ARCH" \
  --cache "$WERKMAP/debs" "${PAKKETTEN[@]}" || fout "de extra pakketten konden niet allemaal worden toegevoegd"

zeg "6/9 De software en de kiosk-inrichting op de schijf zetten"
doel="$ROOTFS$APP_MAP"
mkdir -p "$doel"
tar --exclude=./.git --exclude=./build --exclude=./dist --exclude='*/__pycache__' --exclude=./tests \
    --exclude=./.venv --exclude=./docs/img -cf - . | tar -xf - -C "$doel"
chmod +x "$doel/deploy/appliance/kiosk-start.sh" "$doel/deploy/appliance/mediamount.sh" \
         "$doel/deploy/appliance/xinitrc" 2>/dev/null || true

# De kiosk-gebruiker: Debian live maakt bij het opstarten de gebruiker "user" aan met automatisch
# inloggen op tty1. Onze kiosk zit daarom in /etc/skel, zodat die gebruiker meteen in de app komt.
install -m 644 deploy/appliance/bash_profile "$ROOTFS/etc/skel/.bash_profile"
install -m 644 deploy/appliance/xinitrc "$doel/deploy/appliance/xinitrc"
mkdir -p "$ROOTFS/etc/systemd/system/getty@tty1.service.d"
install -m 644 deploy/appliance/autologin.conf "$ROOTFS/etc/systemd/system/getty@tty1.service.d/autologin.conf"
if [ -f deploy/appliance/mediamount.service ]; then
  install -m 644 deploy/appliance/mediamount.service "$ROOTFS/etc/systemd/system/mediamount.service"
  mkdir -p "$ROOTFS/etc/systemd/system/multi-user.target.wants"
  ln -sf ../mediamount.service "$ROOTFS/etc/systemd/system/multi-user.target.wants/mediamount.service"
fi
if [ -f deploy/appliance/99-werdens-media.rules ]; then
  install -m 644 deploy/appliance/99-werdens-media.rules "$ROOTFS/etc/udev/rules.d/99-werdens-media.rules"
fi

# Het toestandrapport: staat het apparaat in de noodmodus, dan vertelt het zelf op de seriële console
# wat er mis is. Zonder dat is een storing op een machine zonder toetsenbord niet te vinden - dat is
# precies waar het zoeken naar de huidige storing op stukliep.
mkdir -p "$ROOTFS/usr/share/appliance" "$ROOTFS/etc/systemd/system/emergency.target.wants"
install -m 755 deploy/appliance/appliance-toestand.sh "$ROOTFS/usr/share/appliance/appliance-toestand.sh"
install -m 644 deploy/appliance/appliance-toestand.service \
  "$ROOTFS/etc/systemd/system/appliance-toestand.service"
ln -sf ../appliance-toestand.service \
  "$ROOTFS/etc/systemd/system/emergency.target.wants/appliance-toestand.service"

zeg "7/9 LEESMIJ.TXT op de schijf"
# De documenten en de optieboeken (de PDF's) staan niet meer op de schijf: die zijn op verzoek
# van de eigenaar uit de software en van de schijven gehaald. Alleen de LEESMIJ.TXT blijft.
if [ -f deploy/appliance/LEESMIJ.TXT ]; then
  install -m 644 deploy/appliance/LEESMIJ.TXT "$ISO_MAP/LEESMIJ.TXT"
fi

zeg "8/9 Het systeem opnieuw inpakken en de schijf samenstellen"
rm -f "$ISO_MAP/live/filesystem.squashfs"
# `-all-root` is geen detail. De bouw pakt het systeem uit als de gebruiker die de bouw uitvoert - in
# de pijplijn is dat geen root maar gebruiker 1001 - en pakt het daarna weer in. Zonder deze schakelaar
# komt elk bestand in het systeem in handen van díe gebruiker, en dan verliest het setuid-programma
# `mount` zijn bevoegdheid: het weigert met "must be superuser to use mount", de bestandssystemen komen
# niet op en het apparaat valt in de noodmodus. Met `-all-root` hoort alles in het systeem toe aan root,
# zoals op een echte schijf. De rechten blijven ongewijzigd, dus het setuid-bit blijft staan.
mksquashfs "$ROOTFS" "$ISO_MAP/live/filesystem.squashfs" -comp xz -b 512K -all-root -noappend \
  -no-progress >/dev/null || fout "inpakken van het systeem mislukte"

# En meteen kijken of het klopt, in plaats van er een kwartier later achter te komen bij het opstarten.
# Waar het om gaat is de eigenaar: staat `mount` er als root in? Is dat niet zo, dan draait het zonder
# bevoegdheid en weigert elke mount. Of het setuid-bit er nog op staat is voor dit apparaat niet van
# belang (het opstartsysteem voert `mount` als root uit), maar het staat wel in het logboek zodat je
# ziet wat er precies in het systeem zit. `-lln` geeft de eigenaar als getal; het pad wordt met een
# voorvoegsel vermeld, dus er wordt op het einde van de regel vergeleken.
controle="$(unsquashfs -lln "$ISO_MAP/live/filesystem.squashfs" 2>/dev/null \
  | awk '$NF ~ /usr\/bin\/mount$/ { print $1, $2; exit }')"
echo "controle: usr/bin/mount in het systeem -> ${controle:-niet gevonden}"
case "$controle" in
  *0/0) : ;;
  *) echo "--- wat er wél bij mount staat, om te kunnen zien wat er misgaat ---"
     unsquashfs -lln "$ISO_MAP/live/filesystem.squashfs" 2>/dev/null | grep -E "bin/mount" | head -5
     fout "usr/bin/mount hoort van root te zijn (gevonden: ${controle:-niets}); zo valt het apparaat in de noodmodus" ;;
esac

# En hetzelfde voor de documenten. De hele projectmap gaat het systeem in, dus een PDF die ooit
# terugkomt in docs/ zou zo op de schijf van de klant belanden zonder dat iemand het merkt. De
# documenten zijn op verzoek van de eigenaar uit de software gehaald; deze controle maakt dat
# blijvend waar in plaats van een afspraak die je moet onthouden.
#
# Welke bestanden tellen mee: elke PDF onder de programmamap van de software (${APP_MAP}) en onze
# eigen documentnamen, waar ze ook staan. Het systeem bevat zelf ook PDF's die er horen te zijn -
# de testpagina's van het afdrukprogramma (cups) in /usr/share/cups/data - en die mogen deze
# controle niet laten afgaan, anders mislukt elke bouw op andermans documenten. De eerste versie
# van deze controle deed dat wel; daarom staat het patroon hier los en wordt het getoetst.
DOC_PATROON="${APP_MAP}/.*\.pdf$|/(handleiding|ontwerp|bouwplan|onderdelenlijst|meldpunt|opties-[A-Za-z0-9-]+)\.pdf$"
alle_pdfs="$(unsquashfs -lln "$ISO_MAP/live/filesystem.squashfs" 2>/dev/null \
  | awk '$NF ~ /\.pdf$/ { print $NF }' | grep -vE '^$' || true)"
pdfs="$(printf '%s\n' "$alle_pdfs" | grep -E "$DOC_PATROON" | head -5 || true)"
overig="$(printf '%s\n' "$alle_pdfs" | grep -vcE "$DOC_PATROON" || true)"
if [ -n "$pdfs" ]; then
  echo "--- de documenten die er wél in zitten ---"
  echo "$pdfs"
  fout "er zit nog een document in het systeem van de schijf"
fi
echo "controle: documenten in het systeem -> geen (PDF's van het systeem zelf: ${overig:-0}, getolereerd)"

stat -c%s "$ISO_MAP/live/filesystem.squashfs" > "$ISO_MAP/live/filesystem.size"
# Het uitgepakte systeem is nu niet meer nodig en vreet schijfruimte (een paar GB); weg ermee
# voordat de nieuwe schijf wordt samengesteld.
rm -rf "$ROOTFS"
( cd "$ISO_MAP" && find . -type f ! -name md5sum.txt -print0 | sort -z | xargs -0 md5sum > md5sum.txt )

# Het opstartmenu in het Nederlands en zonder wachttijd-verspilling aanpassen.
python3 tools/appliance_menu.py "$ISO_MAP" || echo "LET OP: het opstartmenu is niet aangepast; de schijf start wel op."

mkdir -p "$(dirname "$UIT")"

# Het hybride MBR (nodig om de schijf met een schijfkopie naar een USB-stick te schrijven) zit niet
# meer als los bestand in Debian: de syslinux-pakketten leveren isohdpfx.bin niet meer mee en op de
# live-schijf staat het ook niet. De bouwpijplijn stopte daar met "Given path does not exist on
# disk". Wat wél werkt — en wat de bootbare hulpschijf in deze repo al doet — is het hybride MBR van
# GRUB zelf (grub-pc-bin, boot_hybrid.img). Dat halen we er los bij; het komt niet in het systeem.
GRUB_HULP="$WERKMAP/grub-mbr"
BOOT_HYBRID="$GRUB_HULP/usr/lib/grub/i386-pc/boot_hybrid.img"
if [ ! -f "$BOOT_HYBRID" ]; then
  python3 tools/fetch_debian_packages.py --stil --doel "$GRUB_HULP" --suite "$SUITE" --arch "$ARCH" \
    --cache "$WERKMAP/debs" grub-pc-bin >/dev/null 2>&1 || true
fi
HYBRIDE=()
HYBRIDE_GEDAAN=0
if [ -f "$BOOT_HYBRID" ]; then
  HYBRIDE=(--grub2-mbr "$BOOT_HYBRID" -isohybrid-gpt-basdat)
  HYBRIDE_GEDAAN=1
else
  echo "LET OP: het hybride MBR van GRUB (grub-pc-bin) is niet op te halen. De schijf start wel op"
  echo "        met BIOS en UEFI, maar is niet met een schijfkopie naar een USB-stick te schrijven."
fi

xorriso -as mkisofs -iso-level 3 -full-iso9660-filenames -volid "$SCHIJF_NAAM" \
  -c isolinux/boot.cat -b isolinux/isolinux.bin -no-emul-boot -boot-load-size 4 -boot-info-table \
  -eltorito-alt-boot -e boot/grub/efi.img -no-emul-boot \
  ${HYBRIDE[@]+"${HYBRIDE[@]}"} \
  -o "$UIT" "$ISO_MAP" >/dev/null || fout "samenstellen van de schijf mislukte"

zeg "9/9 De schijf controleren"
xorriso -indev "$UIT" -report_el_torito plain | tee "$WERKMAP/el-torito.txt" >/dev/null
grep -q "El Torito boot img :   1  BIOS" "$WERKMAP/el-torito.txt" || fout "de schijf start niet op met BIOS"
grep -q "El Torito boot img :   2  UEFI" "$WERKMAP/el-torito.txt" || fout "de schijf start niet op met UEFI"
if [ "$HYBRIDE_GEDAAN" = "1" ]; then
  # Zonder hybride MBR is de schijf niet met een schijfkopie naar een USB-stick te schrijven, en
  # dat is net waar de flight case op draait. Dus geen aanname maar een controle op de schijf zelf.
  xorriso -indev "$UIT" -report_system_area plain > "$WERKMAP/systeemgebied.txt" 2>&1 || true
  grep -q "MBR" "$WERKMAP/systeemgebied.txt" \
    || fout "de nieuwe schijf heeft geen hybride MBR en is dus niet naar een USB-stick te schrijven"
  echo "systeemgebied: hybride MBR aanwezig (met een schijfkopie naar USB te schrijven)"
fi
unsquashfs -ls "$ISO_MAP/live/filesystem.squashfs" "$APP_MAP/main_gui.py" >/dev/null \
  || fout "de software staat niet op de nieuwe schijf"
[ -s "$UIT" ] || fout "de schijf is leeg"
echo "El Torito: BIOS en UEFI in orde"
echo "grootte: $(stat -c%s "$UIT") bytes"
echo "versie: $VERSIE"
echo "klaar: $UIT"
