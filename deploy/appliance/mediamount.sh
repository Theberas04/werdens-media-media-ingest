#!/bin/bash
# Koppelt mediageschijven van Werdens Media aan /media/<label>.
#
# Deze pc is bedoeld om beeldmateriaal van klanten op te slaan. Elke schijf met
# een bestandssysteemlabel dat met `WMEDI` begint, wordt hier automatisch aan
# een map onder /media gekoppeld, met lezen en schrijven. Dit script wordt als
# root gedraaid: door systemd bij het opstarten en door udev zodra er een
# schijf wordt aangesloten.
#
# Twee dingen zijn heilig:
#   1. De systeemschijf (waar het opstartsysteem op staat) raken we nooit aan.
#      Anders zou een per ongeluk zo gelabelde systeempartitie kwaad kunnen.
#   2. Eén schijf die niet lukt mag de andere nooit tegenhouden, en dit script
#      mag nooit met een foutcode eindigen. Elke schijf wordt apart opgevangen.
#
# Er wordt per actie precies één Nederlandstalige regel geprint, zodat het
# systeemlogboek leesbaar blijft.

set -eu

MEDIA=/media

# Print één regel naar het systeemlogboek (systemd vangt de uitvoer op).
log() {
    printf '%s\n' "$*"
}

# Bepaal de systeemschijf: het apparaat waarop het opstartsysteem staat en de
# fysieke schijf eronder. Alles daarop slaan we over, dus ook het live-apparaat
# van de opstartschijf.
rootbron=$(findmnt -n -o SOURCE / 2>/dev/null || true)
rootapparaat=$(readlink -f "$rootbron" 2>/dev/null || true)
rootschijf=""
if [ -n "$rootapparaat" ]; then
    rootschijf=$(lsblk -no PKNAME "$rootapparaat" 2>/dev/null || true)
fi

mkdir -p "$MEDIA"

# /dev/disk/by-label bevat voor elke schijf een symbolische koppeling met het
# label als naam. We pakken alleen de labels die met WMEDI beginnen.
for koppeling in /dev/disk/by-label/WMEDI*; do
    # Bestaat er geen enkele schijf met zo'n label, dan blijft het jokerteken
    # letterlijk staan; dan is er niets te doen.
    [ -e "$koppeling" ] || continue

    label=$(basename "$koppeling")
    apparaat=$(readlink -f "$koppeling" 2>/dev/null || true)
    doel="$MEDIA/$label"

    if [ -z "$apparaat" ] || [ ! -b "$apparaat" ]; then
        log "Overgeslagen: $label heeft geen geldig apparaat."
        continue
    fi

    # Nooit het opstartsysteem of het live-apparaat aanraken.
    if [ -n "$rootapparaat" ] && [ "$apparaat" = "$rootapparaat" ]; then
        log "Overgeslagen: $label hoort bij het opstartsysteem."
        continue
    fi
    if [ -n "$rootschijf" ]; then
        schijf=$(lsblk -no PKNAME "$apparaat" 2>/dev/null || true)
        if [ -n "$schijf" ] && [ "$schijf" = "$rootschijf" ]; then
            log "Overgeslagen: $label staat op de systeemschijf."
            continue
        fi
    fi

    # Al gekoppeld of het doel is al in gebruik? Dan niets doen.
    if findmnt -n -o TARGET --source "$apparaat" >/dev/null 2>&1; then
        log "Overgeslagen: $label is al gekoppeld."
        continue
    fi
    if mountpoint -q "$doel" 2>/dev/null; then
        log "Overgeslagen: $doel is al in gebruik."
        continue
    fi

    # Alleen de bestandssystemen die we ondersteunen.
    soort=$(blkid -o value -s TYPE "$apparaat" 2>/dev/null || true)
    case "$soort" in
        ext4|vfat|exfat|ntfs)
            ;;
        *)
            log "Overgeslagen: $label heeft bestandssysteem '$soort', dat koppelen we niet."
            continue
            ;;
    esac

    # Alles hieronder per schijf opvangen: één probleem mag de andere schijven
    # niet tegenhouden.
    if ! mkdir -p "$doel"; then
        log "Mislukt: kon de map $doel niet aanmaken."
        continue
    fi

    if mount -t "$soort" -o rw "$apparaat" "$doel"; then
        log "Gekoppeld: $label op $doel (lezen en schrijven)."
    else
        log "Mislukt: $label kon niet worden gekoppeld."
    fi
done

# Nooit met een foutcode eindigen, ook al lukte een enkele schijf niet.
exit 0
