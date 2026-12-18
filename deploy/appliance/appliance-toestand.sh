#!/bin/sh
# Toestandrapport voor het apparaat in de flight case.
#
# Deze wordt alleen uitgevoerd als het systeem in de noodmodus staat: dan is er iets mis met de
# bestandssystemen en komt de software niet op. Het rapport gaat naar /dev/console - bij dit apparaat
# de seriële console - zodat het te lezen is op een machine waar geen toetsenbord aan hangt, en naar
# het systeemlogboek zodat het later terug te vinden is.
#
# Waarom dit bestaat: bij het zoeken naar een storing bleek `mount` te mislukken zonder één regel
# uitleg (de opstart was stil en het logboek liep nog niet), waardoor niet te zien was wat er misging.
# Voortaan vertelt het apparaat het zelf, op het moment dat het misgaat.
set -u

rapport() {
  echo
  echo "=== TOESTAND VAN HET APPARAAT (noodmodus: de bestandssystemen kwamen niet goed op) ==="
  echo "--- datum ---"
  date -Is 2>/dev/null || date
  echo "--- opstartregel ---"
  cat /proc/cmdline 2>/dev/null
  echo "--- gemounte bestandssystemen ---"
  findmnt -o TARGET,SOURCE,FSTYPE,OPTIONS 2>/dev/null || mount
  echo "--- mappen ---"
  ls -ld / /run /run/lock /run/initramfs /dev /dev/hugepages /dev/mqueue \
      /sys/kernel/debug /sys/kernel/tracing /sys/fs/fuse/connections 2>&1
  echo "--- rechten en mogelijkheden van dit proces ---"
  grep -E "^(Uid|Gid|CapEff|CapBnd|NoNewPrivs|Seccomp|NSpid)" /proc/self/status 2>/dev/null
  echo "--- proef: schrijven op de wortel ---"
  if (: > /proef-schrijfbaar) 2>&1; then
    echo "de wortel is schrijfbaar"
    rm -f /proef-schrijfbaar
  else
    echo "de wortel is NIET schrijfbaar"
  fi
  echo "--- proef: tmpfs op /run/lock ---"
  mount -t tmpfs tmpfs /run/lock 2>&1
  echo "proef /run/lock -> $?"
  echo "--- proef: hugetlbfs op /dev/hugepages ---"
  mount -t hugetlbfs hugetlbfs /dev/hugepages 2>&1
  echo "proef /dev/hugepages -> $?"
  echo "--- laatste kernelmeldingen ---"
  dmesg 2>/dev/null | tail -40
  echo "--- diensten die mislukten ---"
  systemctl --failed --no-pager 2>/dev/null
  echo "--- het opstartlogboek van deze keer, tot de eerste fout ---"
  journalctl -b --no-pager -p warning..alert 2>/dev/null | tail -30
  echo "=== EINDE TOESTAND ==="
  echo
}

bewaar=$(mktemp -p /run 2>/dev/null || echo /run/appliance-toestand.txt)
rapport > "$bewaar" 2>&1
cat "$bewaar" > /dev/console 2>&1
cat "$bewaar" >> /var/log/appliance-toestand.log 2>&1 || true
