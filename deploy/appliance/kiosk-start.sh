#!/bin/bash
# Start de Werdens Media innamesoftware in kioskmodus.
#
# Deze pc mag alleen de innamesoftware tonen. Toch kan een programma om wat voor
# reden dan ook meteen na het starten stoppen: een ontbrekende instelling, een
# scherm dat nog niet klaar is, een stroomstoring. In dat geval proberen we het
# een paar keer opnieuw in plaats van de kiosk meteen op te geven. Blijft het
# programma telkens binnen tien seconden stoppen, dan is er iets structureel mis
# en gaan we met een leesbare melding terug naar de console, zodat een
# onderhoudsmonteur kan inloggen en kijken wat er aan de hand is.
#
# Er komt nooit een oneindige lus: maximaal drie herstarts, daarna stoppen we
# met opzet.

set -eu

# De huis-map van de gebruiker die de schijf zelf aanmaakt (Debian live doet dat bij het
# opstarten). Nooit hard invullen: een andere gebruikersnaam zou het logboek in een map zetten
# die niet bestaat, en dan stopt het script meteen.
: "${HOME:=$(getent passwd "$(id -u)" | cut -d: -f6)}"
export HOME

LOGBOEK="$HOME/werdens-kiosk.log"
PROGRAMMA=/opt/werdens-media-ingest/main_gui.py
MAX_HERSTARTS=3

# Schrijft één regel met tijdstempel naar het logboek en naar het scherm. Ook naar de seriële
# console: daardoor kan de opstartproef in de pijplijn lezen dat deze kiosk werkelijk is gestart.
log() {
    printf '%s %s\n' "$(date '+%Y-%m-%d %H:%M:%S')" "$*" | tee -a "$LOGBOEK"
    printf 'WERDENS KIOSK: %s\n' "$*" > /dev/console 2>/dev/null || true
}

# Het aantal herstarts dat we al gedaan hebben.
herstart=0

while true; do
    log "De innamesoftware wordt gestart (poging $((herstart + 1)))."
    start=$(date +%s)

    # Draai het programma. De `|| code=$?` houdt de afsluitcode van het programma vast én zorgt dat
    # een afwijkende code het script niet meteen stopt, ook al staat `set -e` aan.
    code=0
    python3 "$PROGRAMMA" --kiosk || code=$?

    einde=$(date +%s)
    gelopen=$((einde - start))

    if [ "$gelopen" -ge 10 ]; then
        # Het programma heeft gewoon even gedraaid en is daarna normaal gestopt.
        # Dat is geen storing: niet herstarten, maar terug naar de console.
        log "De innamesoftware is na ${gelopen} seconden gestopt (afsluitcode $code). Geen herstart; terug naar de console."
        break
    fi

    herstart=$((herstart + 1))
    if [ "$herstart" -ge "$MAX_HERSTARTS" ]; then
        # Te vaak binnen tien seconden gestopt: dit is geen toeval meer.
        log "De innamesoftware stopte $MAX_HERSTARTS keer binnen tien seconden (laatste afsluitcode $code). Gestopt met herstarten."
        log "Meld dit bij Werdens Media. Op een andere console (Ctrl+Alt+F2) kan worden ingelogd."
        break
    fi

    log "De innamesoftware stopte binnen tien seconden (afsluitcode $code; herstart $herstart van $MAX_HERSTARTS)."
    sleep 2
done

# Netjes terug naar de console. Hier staat geen oneindige lus: we zijn klaar.
exit 0
