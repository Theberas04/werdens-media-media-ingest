#!/usr/bin/env bash
# Bouwt de bootbare Werdens Media Media Ingest-schijf (hybride ISO).
#
# Resultaat: een ISO die zowel met BIOS als met UEFI opstart, met een eigen
# opstartmenu in Werdens Media-huisstijl. Op de schijf staan de Windows-software,
# de documentatie en de optieboeken; het menu kan ook de computer gewoon van de
# interne schijf laten opstarten.
#
# Gebruik: tools/make_bootable_iso.sh <uitvoer.iso> <staging-map> [titel-versie]
set -euo pipefail

UIT="${1:?gebruik: make_bootable_iso.sh <uitvoer.iso> <staging-map> [versie]}"
STAGING="${2:?gebruik: make_bootable_iso.sh <uitvoer.iso> <staging-map> [versie]}"
VERSIE="${3:-0.0.0}"
LABEL="WERDENS_MEDIA_INGEST"

for gereedschap in xorriso grub-mkimage grub-mkstandalone mformat mmd mcopy; do
  command -v "$gereedschap" >/dev/null || { echo "FOUT: $gereedschap ontbreekt in PATH" >&2; exit 2; }
done

GRUB_LIB="${GRUB_LIB:-/usr/lib/grub}"
ISOHDPFX="${ISOHDPFX:-/usr/lib/ISOLINUX/isohdpfx.bin}"
for bestand in "$GRUB_LIB/i386-pc" "$GRUB_LIB/x86_64-efi"; do
  [ -d "$bestand" ] || { echo "FOUT: GRUB-modules ontbreken: $bestand" >&2; exit 2; }
done

BOOT_MODULES="biosdisk iso9660 part_msdos part_gpt search search_label search_fs_file normal configfile linux loopback chain echo test cat sleep halt reboot png gfxterm gfxterm_background all_video font vbe videoinfo"
EFI_MODULES="iso9660 part_msdos part_gpt search search_label search_fs_file normal configfile linux loopback chain echo test cat sleep halt reboot png gfxterm gfxterm_background all_video font videoinfo efi_gop"

werk="$(mktemp -d)"
trap 'rm -rf "$werk"' EXIT

mkdir -p "$STAGING/boot/grub"

cat > "$STAGING/boot/grub/efi-inspring.cfg" <<'EFI'
# Zoek de schijf en lees het echte menu.
# Er wordt gezocht op LEESMIJ.TXT: dat bestand staat alleen op deze schijf en
# niet in het eigen opstartgeheugen, zodat dit bestand zichzelf niet opnieuw leest.
insmod iso9660
insmod part_msdos
insmod part_gpt
insmod fat
insmod search_fs_file
insmod search_label
search --no-floppy --set=root --file /LEESMIJ.TXT
if [ -z "$root" ]; then
  search --no-floppy --set=root --label WERDENS_MEDIA_INGEST
fi
if [ -f ($root)/boot/grub/grub.cfg ]; then
  set prefix=($root)/boot/grub
  export prefix
  configfile ($root)/boot/grub/grub.cfg
fi
echo "Het opstartmenu op deze schijf kon niet worden gevonden."
echo "Apparaat: $root"
echo "De computer wordt over dertig seconden opnieuw opgestart."
sleep 30
reboot
EFI

echo "== BIOS-opstartcode bouwen =="
grub-mkimage -O i386-pc-eltorito -d "$GRUB_LIB/i386-pc" -p /boot/grub -o "$STAGING/boot/grub/bios.img" \
  $BOOT_MODULES >/dev/null

echo "== UEFI-opstartcode bouwen =="
grub-mkstandalone -O x86_64-efi -d "$GRUB_LIB/x86_64-efi" \
  --modules="$EFI_MODULES" \
  -o "$werk/bootx64.efi" \
  "boot/grub/grub.cfg=$STAGING/boot/grub/efi-inspring.cfg" >/dev/null

echo "== EFI-partitie maken =="
dd if=/dev/zero of="$STAGING/boot/grub/efi.img" bs=1M count=8 status=none
mformat -i "$STAGING/boot/grub/efi.img" -v EFI ::
mmd -i "$STAGING/boot/grub/efi.img" ::/EFI ::/EFI/BOOT
mcopy -i "$STAGING/boot/grub/efi.img" "$werk/bootx64.efi" ::/EFI/BOOT/BOOTX64.EFI

GRUB_MBR=()
if [ -f "$GRUB_LIB/i386-pc/boot_hybrid.img" ]; then
  # MBR van GRUB zelf: de schijf is dan ook met dd naar een USB-stick te schrijven.
  GRUB_MBR=(--grub2-mbr "$GRUB_LIB/i386-pc/boot_hybrid.img" -isohybrid-gpt-basdat)
elif [ -f "$ISOHDPFX" ]; then
  GRUB_MBR=(-isohybrid-mbr "$ISOHDPFX" -isohybrid-gpt-basdat)
else
  echo "LET OP: geen hybride MBR gevonden; de schijf start wel op, maar is minder geschikt om met dd naar USB te schrijven." >&2
fi

echo "== ISO samenstellen =="
xorriso -as mkisofs \
  -iso-level 3 \
  -full-iso9660-filenames \
  -volid "$LABEL" \
  -publisher "Werdens Media" \
  -p "Werdens Media Media Ingest $VERSIE" \
  -eltorito-boot boot/grub/bios.img \
  -no-emul-boot -boot-load-size 4 -boot-info-table \
  --eltorito-catalog boot/grub/boot.cat \
  -eltorito-alt-boot \
  -e boot/grub/efi.img \
  -no-emul-boot \
  "${GRUB_MBR[@]}" \
  -o "$UIT" \
  "$STAGING" >/dev/null

test -s "$UIT" || { echo "FOUT: geen ISO geschreven" >&2; exit 3; }
echo "ISO klaar: $UIT ($(stat -c %s "$UIT") bytes)"
