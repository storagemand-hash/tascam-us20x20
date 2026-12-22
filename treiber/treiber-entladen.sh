#!/bin/bash
# Zurück zum normalen Ubuntu-Treiber snd-usb-audio (entlädt einen selbst gebauten, egal welchen).
# Das US-20x20 läuft danach ohne seine Korrekturen (siehe LIESMICH.md).
#   bash treiber-entladen.sh
# Ein Neustart hat dieselbe Wirkung.
# Log (wird angehängt): logs/treiber.log

DIR="$(cd "$(dirname "$0")" && pwd)"
mkdir -p "$DIR/logs"
exec > >(tee -a "$DIR/logs/treiber.log") 2>&1
echo; echo "######## $(date '+%F %T')  $(basename "$0") $*"

ok()   { echo "  [ok]     $*"; }
fail() { echo "  [FEHLER] $*"; systemctl --user start pipewire.socket pipewire-pulse.socket wireplumber 2>/dev/null; exit 1; }

if [ "$(cat /sys/module/snd_usb_audio/taint 2>/dev/null)" != "O" ]; then
  ok "Es läuft bereits der Ubuntu-Treiber (oder keiner)."
  exit 0
fi
sudo -v || fail "sudo nicht möglich"
systemctl --user stop pipewire.socket pipewire-pulse.socket pipewire pipewire-pulse wireplumber
sleep 1
sudo rmmod snd_usb_audio 2>/dev/null; sudo rmmod snd_usbmidi_lib 2>/dev/null
lsmod | grep -q '^snd_usb_audio ' && fail "snd_usb_audio lässt sich nicht entladen ('fuser -v /dev/snd/*')"
sudo modprobe snd_usb_audio || fail "Ubuntu-Treiber lässt sich nicht laden"
systemctl --user start pipewire.socket pipewire-pulse.socket wireplumber
[ -z "$(cat /sys/module/snd_usb_audio/taint)" ] && ok "Ubuntu-Treiber aktiv" || echo "  [WARNUNG] taint = $(cat /sys/module/snd_usb_audio/taint)"
