#!/bin/bash
# Lädt den US-20x20-Treiber (snd-usb-audio mit den US-20x20-Patches) anstelle des Ubuntu-Treibers.
# Passt kein Build zum laufenden Kernel (erster Start, Kernel-Update), wird er vorher automatisch
# mit bau/bauen.sh gebaut und signiert (1-2 Minuten, fragt nach sudo).
#
# Als normaler Benutzer ausführen:
#   bash treiber-laden.sh       # laden (vorher bauen, falls nötig)
#   bash treiber-laden.sh -f    # neu laden, auch wenn schon geladen
#   bash treiber-laden.sh -b    # neu bauen erzwingen, dann laden
# Zurück zum Ubuntu-Treiber: treiber-entladen.sh (oder neu starten).
# Log (wird angehängt): logs/treiber.log
#
# Es gibt immer nur EIN snd-usb-audio. Solange dieser Treiber geladen ist, wird das Eleven Rack nicht erkannt.

DIR="$(cd "$(dirname "$0")" && pwd)"
mkdir -p "$DIR/logs"
exec > >(tee -a "$DIR/logs/treiber.log") 2>&1
echo; echo "######## $(date '+%F %T')  $(basename "$0") $*"
KV=$(uname -r | cut -d- -f1)
BUILD="${US20X20_BUILD:-$HOME/us20x20-build/linux-source-$KV}"
MOD="$BUILD/sound/usb"

ok()   { echo "  [ok]     $*"; }
fail() { echo "  [FEHLER] $*"; systemctl --user start pipewire.socket pipewire-pulse.socket wireplumber 2>/dev/null; exit 1; }

echo "== Prüfungen"
BAUEN=""
if [ "$1" = "-b" ]; then BAUEN="erzwungen (-b)"
elif [ ! -f "$MOD/snd-usb-audio.ko" ] || [ ! -f "$MOD/snd-usbmidi-lib.ko" ]; then BAUEN="noch kein Build vorhanden"
elif [ "$(modinfo -F vermagic "$MOD/snd-usb-audio.ko" | awk '{print $1}')" != "$(uname -r)" ]; then
  BAUEN="Build ist für Kernel $(modinfo -F vermagic "$MOD/snd-usb-audio.ko" | awk '{print $1}')"
fi
if [ -n "$BAUEN" ]; then
  [ -n "$US20X20_BUILD" ] && fail "Bauen nötig ($BAUEN), aber US20X20_BUILD gesetzt – dort bitte selbst bauen"
  echo "== Bauen nötig: $BAUEN"
  bash "$DIR/bau/bauen.sh" || fail "Bauen fehlgeschlagen, siehe $DIR/logs/bauen.log"
fi
ok "Module gefunden: $MOD"

VM=$(modinfo -F vermagic "$MOD/snd-usb-audio.ko" | awk '{print $1}')
[ "$VM" = "$(uname -r)" ] \
  || fail "Module wurden für Kernel $VM gebaut, läuft aber $(uname -r). Neu bauen: treiber-laden.sh -b"
ok "Kernel passt: $VM"

if [ "$(mokutil --sb-state 2>/dev/null | grep -c enabled)" = 1 ]; then
  [ -n "$(modinfo -F signer "$MOD/snd-usb-audio.ko")" ] || fail "Secure Boot an, aber Modul nicht signiert (treiber-laden.sh -b; MOK: bau/mok-einrichten.sh)"
  ok "Secure Boot an, Modul signiert von: $(modinfo -F signer "$MOD/snd-usb-audio.ko")"
fi

# Welcher Treiber läuft? srcversion statt taint: taint=O hätte auch ein anderer selbst gebauter (z. B. Eleven Rack).
SOLL=$(modinfo -F srcversion "$MOD/snd-usb-audio.ko")
if [ "$(cat /sys/module/snd_usb_audio/srcversion 2>/dev/null)" = "$SOLL" ] && [ "$1" != "-f" ] && [ "$1" != "-b" ]; then
  ok "US-20x20-Treiber ist bereits geladen (zum Neuladen: -f)"
  exit 0
fi

echo "== Treiber tauschen"
sudo -v || fail "sudo nicht möglich"
systemctl --user stop pipewire.socket pipewire-pulse.socket pipewire pipewire-pulse wireplumber
sleep 1
sudo modprobe -r snd_usb_audio 2>/dev/null || sudo rmmod snd_usb_audio snd_usbmidi_lib 2>/dev/null
lsmod | grep -q '^snd_usb_audio ' && fail "snd_usb_audio lässt sich nicht entladen (Programm hält die Karte offen? 'fuser -v /dev/snd/*')"
lsmod | grep -q '^snd_usbmidi_lib ' && sudo rmmod snd_usbmidi_lib
ok "alter Treiber entladen"

for m in $(modinfo -F depends "$MOD/snd-usb-audio.ko" "$MOD/snd-usbmidi-lib.ko" | tr ',' ' '); do
  case $m in snd-usbmidi-lib|snd_usbmidi_lib) ;; *) sudo modprobe "$m" ;; esac
done
sudo insmod "$MOD/snd-usbmidi-lib.ko" || fail "insmod snd-usbmidi-lib fehlgeschlagen"
sudo insmod "$MOD/snd-usb-audio.ko"   || fail "insmod snd-usb-audio fehlgeschlagen ('Key was rejected' = MOK nicht eingetragen: bau/mok-einrichten.sh)"
ok "gepatchter Treiber geladen"

systemctl --user start pipewire.socket pipewire-pulse.socket wireplumber

echo "== Kontrolle"
sleep 3
[ "$(cat /sys/module/snd_usb_audio/srcversion)" = "$SOLL" ] && ok "US-20x20-Treiber aktiv" || echo "  [WARNUNG] geladener Treiber ist nicht der erwartete (srcversion $(cat /sys/module/snd_usb_audio/srcversion))"
CARD=$(grep -l US20x20 /proc/asound/card*/id 2>/dev/null | head -1 | xargs -r dirname)
if [ -n "$CARD" ]; then
  ok "US-20x20 ist $(basename "$CARD")"
  R=$(grep -A8 "Altset 1" "$CARD/stream0" | grep Rates | head -1 | sed 's/^ *//')
  echo "$R" | grep -q 192000 && echo "  [WARNUNG] Altset 1 bietet noch 192 kHz an: $R" || ok "Quirk aktiv: Altset 1 $R"
else
  echo "  [HINWEIS] US-20x20 nicht gefunden (nicht eingesteckt oder ausgeschaltet?)"
fi
for i in $(seq 1 15); do
  pactl list short cards 2>/dev/null | grep -qi us-20x20 && break; sleep 1
done
pactl list short cards 2>/dev/null | grep -qi us-20x20 \
  && ok "PipeWire sieht das US-20x20" \
  || echo "  [WARNUNG] PipeWire sieht das US-20x20 nicht (inotify-Limit? 'journalctl --user -u wireplumber -b | tail')"
echo "Fertig."
